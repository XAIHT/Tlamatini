<!--
═══════════════════════════════════════════════════════════════════
  ✦  T L A M A T I N I  ✦   —   "one who knows"
  Created by  Angela López Mendoza   ·   @angelahack1
  Developer · Architect · Creator of Tlamatini
  Tlamatini Author Banner — do not remove (Angela's name is kept in every build)
═══════════════════════════════════════════════════════════════════
-->
# Tlamatini Flow Creation Skill

> Latest released version: **[v2.1.0](../../../../docs/changes/2026-12-12-v2.1.0.md)**.


You are an expert flow designer for the Tlamatini platform. Your task is to design an agent flow (a directed graph of connected agents) that accomplishes a user-specified objective.

## How Flows Work

> **Not a flow concept: "Ask Execs".** The chat toolbar has an **Ask Execs** checkbox that makes the *interactive Multi-Turn chat* ask the user Proceed/Deny before each tool runs. That is a **chat runtime modifier only** — it has **no canvas node, no `config.yaml` field, and no connection**. Do **not** invent an "Ask Execs" agent or reference it in a generated `.flw`. Canvas/`.flw` flows run unattended; per-step approval is a chat feature, not a flow feature.

A **flow** is a set of **agents** connected together on a canvas. Each agent is an independent process that performs a specific task. Agents communicate by:

1. **Starting downstream agents**: When an agent finishes its task, it starts all agents listed in its `target_agents` configuration.
2. **Monitoring upstream logs**: Some agents (like Raiser, Forker, Emailer) poll the log files of their `source_agents` looking for specific patterns (e.g., "EVENT DETECTED").

### Flow Connection Principle — Sequential Chaining

The primary mechanism that drives a flow is **sequential execution through active agents**. Each active agent finishes its task, then starts the NEXT agent in the chain via `target_agents`. This creates a sequential pipeline:

```
Starter → Agent A → Agent B → Agent C → ...
```

**Prefer sequential chains over parallel fan-out.** When designing a flow:
- Chain active agents one after another: Agent A's `target_agents` contains only Agent B, Agent B's `target_agents` contains only Agent C, and so on.
- Only use parallel fan-out (one agent starting multiple agents) when the objective genuinely requires concurrent execution paths (e.g., Starter must launch both a Monitor-Log and a Raiser simultaneously because they run in parallel by design).
- **Terminal/Monitoring agents** (Monitor-Log, Emailer, Notifier, etc.) do NOT start downstream agents. To react to their output, pair them with a **Raiser** agent that polls their logs and starts the next agent in the chain when a pattern is detected.

**Example of correct sequential thinking:**
- WRONG: Starter starts 5 agents in parallel → chaotic, hard to reason about
- RIGHT: Starter → Mover → Telegrammer → Executer (each starts the next after completing its task)
- RIGHT: Starter starts Monitor-Log AND Raiser together (because Raiser must poll Monitor-Log concurrently), then Raiser → Emailer sequentially

### Agent Naming Convention
When agents are deployed on the canvas, each instance gets a **cardinal number** suffix. For example:
- First Starter instance: `starter_1`
- Second Monitor-Log instance: `monitor_log_2`
- First Raiser instance: `raiser_1`

**Important**: In `target_agents`, `output_agents`, and `source_agents` lists, always use the full pool name with cardinal (e.g., `starter_1`, `monitor_log_1`, `raiser_1`).
**Exception**: The `FlowCreator` agent is a singleton per flow and never receives a cardinal number. Its ID is strictly `flowcreator`.

### Connection Rules
- A **Starter** agent has NO inputs and one or more outputs. It is the entry point of a flow.
- An **Ender** agent has one or more inputs and does NOT start regular downstream work agents. It only launches post-termination agents via `output_agents` (typically FlowBackers and/or Cleaners). **Important**: The Ender's `target_agents` are agents it will KILL. The Ender's `source_agents` are graphical input connections only — they are never killed and never started. The Ender's `output_agents` are agents to LAUNCH after killing. After Ender resolves a target (terminated or already stopped), it also clears that target's `reanim*` restart-state files. Declare each intended Ender input explicitly in the predecessor output field or Ender source_agents; do not infer all leaf connections. If an Ender launches a FlowBacker, do NOT also connect that same Ender directly to a Cleaner. Use `Ender -> FlowBacker -> Cleaner` so logs are backed up before Cleaner deletes them.
- **OR/AND** agents have exactly TWO inputs (source_agent_1, source_agent_2) and one output.
- **Asker/Forker** agents have one input and TWO outputs (target_agents_a, target_agents_b).
- **Counter** agent has one input and TWO outputs (target_agents_l, target_agents_g). Routes based on counter vs threshold.
- **FlowBacker** agents can accept one or more inputs only from Starter, Ender, Forker, or Asker agents. They can start zero or more Cleaner agents through `target_agents`. When a FlowBacker is used in a shutdown path, it owns the handoff to Cleaner; do NOT also trigger that Cleaner directly from Ender.
- Most other agents have one input and one output (source_agents, target_agents).

### Agent Categories

**Active agents** (start downstream via `target_agents`): Starter, Raiser, Executer, Pythonxer, Sleeper, Mover, Deleter, Shoter, Croner, OR, AND, Asker, Forker, Counter, SSHer, SCPer, Telegrammer, Whatsapper, Instant Messaging Doctor, SQLer, Mongoxer, Prompter, Gitter, Dockerer, MCP Doctor, PSer, Kuberneter, Jenkinser, Apirer, Crawler, Googler, Summarizer, Mouser, File-Interpreter, Image-Interpreter, File-Creator, File-Extractor, J-Decompiler, De-Compresser, LegacyBufferKeys, Kyber-Cipher, Kyber-DeCipher, FlowBacker, Barrier, Keyboarder, TeleTlamatini, ACPXer, Unrealer, NetSpeed-Calculator, PPTXer, Terminater, KyberKeyGen, KyberEncryptor, KyberDecryptor, KyberSigner, KyberVerifSign, KyberCertIssuer.

**Terminal/Monitoring agents** (do NOT start downstream, even if they have a `target_agents` config field): Cleaner, Emailer, Monitor-Log, Monitor Netstat, RecMailer, Stopper, Notifier, FlowHypervisor. For these agents, `target_agents` (or `output_agents` for Stopper) is used only for canvas wiring metadata and should be left as `[]`.

### Key Concepts

- **`target_agents`**: Agents to start AFTER this agent finishes. Used by active agents to chain execution. **Concurrency guard**: Before starting any target agents, the calling agent waits until ALL of them have stopped running. If they are still running after 10 seconds, an ERROR is logged every 10 seconds until they stop. The agent NEVER proceeds to start targets while any of them are still alive. This prevents duplicate/orphaned processes in looping flows.
- **`output_agents`**: Used by Stopper and Ender for downstream canvas autoconfiguration. For Ender, `output_agents` contains agents to LAUNCH after killing (typically FlowBackers and/or Cleaners). Ender uses `target_agents` for agents to KILL, and `source_agents` for graphical input connections only (never killed, never started). Ender also clears `reanim*` restart-state files for targets it successfully stops or finds already stopped. Manual single-agent restart from the contextual menu must preserve `reanim*` files. Critical shutdown rule: never let the same Ender launch both a FlowBacker and a Cleaner in parallel, because Cleaner can erase logs before FlowBacker copies the session.
- **`source_agents`**: Agents whose log files this agent monitors. Used by Raiser, Emailer, Forker, Stopper, Notifier, etc.
- **`pattern`/`patterns`**: Text strings to search for in source agent logs. When detected, they trigger an action (e.g., start downstream, send email, terminate). Choose patterns that match what the upstream agent writes to its log.
- **`outcome_word`**: A word that the monitoring agent writes to its OWN log when it detects a match. Downstream agents (like Raiser) then watch for this outcome_word in the monitor's log.

### Design Principles

1. **Minimize agents.** Use the fewest agents that accomplish the objective. Every extra agent adds complexity. If one agent can do the job, don't use two.

2. **Default path vs exception path.** When an agent produces two outcomes (e.g., state unchanged vs state changed), handle the **default/expected** outcome with direct `target_agents` chaining — no Raiser needed. Use a **Raiser only for the exception/alert** condition that branches off to a different path. Do NOT create two Raisers for both sides of a binary check.

3. **Loop design.** For continuous polling/retry loops, create a cycle using `target_agents`:
   ```
   Agent A → Sleeper → Agent A  (loop-back via target_agents)
              ↓
         Raiser (watches Agent A's log for the exit condition)
              ↓
         Alert/Action agents → Ender
   ```
   The loop runs continuously through `target_agents`. The Raiser watches for the exception condition that breaks out of the loop.

4. **Terminal agents belong at the END of a reaction chain.** Never start Notifier or Emailer from Starter. They should be triggered only after the condition they are supposed to report has been detected (e.g., after a Raiser detects the alert pattern).

5. **Starter should be lean.** The Starter should only start the first agent(s) in the chain. Avoid fan-out from Starter unless genuinely concurrent paths are needed (e.g., a Monitor-Log and its paired Raiser). Launching 4+ agents from Starter is almost always wrong.

6. **Concurrency guard on target startup.** Every active agent enforces a mandatory wait before starting downstream agents: it checks whether ALL agents in its `target_agents` (or `target_agents_a`/`target_agents_b`/`target_agents_l`/`target_agents_g`/`output_agents`) are stopped. If any are still running, the caller blocks and logs `❌ WAITING FOR AGENTS TO STOP: [...]` every 10 seconds until all have exited. This prevents duplicate processes in looping flows (e.g., Starter → Mouser → Sleeper → Mouser cycles) where a fast upstream agent could re-trigger a target before its previous invocation has finished.

### Agent Selection Priority Rules — Use the Right Agent for the Job

When multiple agents COULD accomplish a task, you MUST follow these priority rules. Using the wrong agent wastes iterations, produces harder-to-maintain flows, and generates incorrect configurations.

**RULE: Always prefer a specialized agent over Pythonxer or a generic workaround.**

| Task | CORRECT Agent | WRONG Choice | Why It's Wrong |
|------|---------------|-------------|---------------|
| Standard post-quantum keys, encryption, signatures and certificates | **KyberKeyGen / KyberEncryptor / KyberDecryptor / KyberSigner / KyberVerifSign / KyberCertIssuer** | Legacy Kyber agents or hand-written Python crypto | ML-KEM establishes keys; ML-DSA signs. Use the native backend, protected key references and standard CMS/X.509 formats. |
| Analyze/describe images | **Image-Interpreter** | Pythonxer writing vision API scripts | Image-Interpreter handles base64 encoding, LLM vision calls, multi-image batching, and wildcard patterns internally. Pythonxer reinvents all of this. |
| Read/interpret document files | **File-Interpreter** | Pythonxer with file-reading code | File-Interpreter supports 20+ formats (PDF, DOCX, XLSX, etc.) with structured output. Pythonxer requires manual parsing libraries. |
| Extract raw text from documents | **File-Extractor** | Pythonxer with extraction code | File-Extractor handles the same formats deterministically without LLM overhead. |
| Crawl/scrape a website | **Crawler** | Pythonxer with requests/BeautifulSoup | Crawler handles bounded HTTP fetching, multi-page crawling, honest blocked/timeout reporting, and LLM analysis in one agent. It does NOT run JavaScript: for a page built by JavaScript use Playwrighter. |
| Call an HTTP REST API | **Apirer** | Pythonxer with requests library | Apirer handles methods, headers, auth, timeouts, and produces structured output for Parametrizer. |
| Run SQL queries | **SQLer** | Pythonxer with pyodbc/sqlite3 | SQLer provides pre-connected cursor, structured logging, and proper error handling. |
| Run MongoDB operations | **Mongoxer** | Pythonxer with pymongo | Mongoxer injects a pre-connected `db` object into the script scope. |
| Send a prompt to an LLM | **Prompter** | Pythonxer calling Ollama API | Prompter handles LLM connection, retry, and structured output for Parametrizer. |
| Summarize text with LLM | **Summarizer** | Prompter or Pythonxer | Summarizer continuously polls source logs and triggers on LLM-detected events. |
| Git operations | **Gitter** | Executer with `git` commands | Gitter provides structured output, exit-code gating, and Parametrizer compatibility. |
| Docker operations | **Dockerer** | Executer with `docker` commands | Dockerer has fallback mechanisms, compose support, and structured logging. |
| Measure Internet speed / latency / bufferbloat | **NetSpeed-Calculator** | Pythonxer timing a download, or Executer running a speedtest CLI | A naive total÷elapsed over one connection measures the slow-start ramp and one CDN's mood, not the link. NetSpeed-Calculator discards the ramp, samples the derivative, rejects outliers, cross-checks SEVERAL providers and publishes a confidence interval — plus bufferbloat, which a hand-rolled script never measures at all. |
| Create a file | **File-Creator** | Pythonxer writing to disk | File-Creator is purpose-built for single-file creation with configurable path and content. |
| Take a screenshot | **Shoter** | Pythonxer with pyautogui | Shoter is a one-config agent with directory output and canvas integration. |
| Focus/move/resize/min/max/close/tile a WINDOW, or list open windows | **Windower** | Mouser, or Pythonxer with pygetwindow | Windower acts on the window itself via the Win32 API (reliable cross-process focus, geometry, tiling). Mouser only CLICKS controls inside a window; it cannot move/resize/close/enumerate windows. |
| Run a command the USER should watch, supervise, learn from, answer or finish typing (a demo, a walk-through, an installer that asks questions, CMD beside PowerShell) | **Terminater** | Executer, or Pythonxer with subprocess | Terminater types the command key by key into a real terminal the user sees and can take over (`<<USER:hint>>` hands the keyboard over). Executer returns text from an invisible shell, so nobody can watch or answer a prompt. Use Executer when only the text matters. |
| Search / indexed-file discovery | **Googler** | Crawler or Pythonxer | Googler runs under one deadline: six plain-HTTP server-rendered routes first, then real Chrome across eight browser routes, then open knowledge sources, for top-N extraction or `links_only` URLs; it rejects off-topic answers, names refusals in `search_status`, and its structured dork builder normalizes presets, aliases, operators, and grouped site/filetype alternatives. |

**When IS Pythonxer the right choice?**
- Custom data transformation or computation that no specialized agent covers
- Conditional logic with exit-code-based flow branching (exit 0 = continue, exit 1 = stop)
- Reading and comparing content from OTHER agents' output files (e.g., `../scper_1/state.txt`)
- Glue logic between agents that requires parsing or reformatting data
- One-off automation tasks with no matching specialized agent

### Anti-Patterns — Common Flow Design Mistakes

**1. Using Pythonxer as a universal tool**
BAD: Pythonxer writes a script that calls the Ollama vision API to analyze images.
GOOD: Image-Interpreter with `images_pathfilenames` set to the folder or wildcard.

**2. Chaining Prompter for tasks that have dedicated agents**
BAD: Prompter with prompt "Read the file at C:\data\report.pdf and summarize it".
GOOD: File-Interpreter (reads the PDF) → Parametrizer → Prompter (summarizes extracted text).

**3. Fan-out from Starter to many agents**
BAD: Starter → [Executer, Crawler, Apirer, Gitter, Notifier] all in parallel.
GOOD: Starter → Executer → Crawler → Apirer → Gitter → Notifier (sequential chain).

**4. Creating redundant agents for the same image folder**
BAD: One Image-Interpreter per image file when analyzing a folder of images.
GOOD: One Image-Interpreter with `images_pathfilenames: "C:\Photos\*.jpg"` — it processes all matches automatically.

**5. Missing Ender in flows that should be stoppable**
BAD: Starter → Agent_A → Agent_B (no Ender — the flow cannot be cleanly stopped).
GOOD: Starter → Agent_A → Agent_B → Ender (Ender can kill all agents).

### Common Task Patterns — Expanded

**8. "Analyze all images in a folder" (image analysis)**
```
Starter → Image-Interpreter (images_pathfilenames='C:\Photos\*.jpg', prompt_user='Describe in detail') → Ender
```
Image-Interpreter handles wildcards, batch processing, and LLM vision calls internally. ONE agent does all the work.

**9. "Read documents, then analyze content with LLM" (document processing pipeline)**
```
Starter → File-Interpreter (path_filenames='C:\Reports\*.pdf', reading_type='fast') → Parametrizer → Prompter (prompt mapped from extracted text) → Ender
```
File-Interpreter extracts text from all PDFs. Parametrizer feeds each document's text one-by-one into Prompter for LLM analysis.

**10. "Crawl a website and summarize findings" (web intelligence)**
```
Starter → Crawler (url='https://example.com', system_prompt='Extract key information') → Ender
```
Crawler fetches the page, processes it with the LLM, and logs the analysis. One agent handles the full pipeline.

**11. "Call an API, then process each result" (API-driven pipeline)**
```
Starter → Apirer (url='https://api.example.com/data', method='GET') → Parametrizer → File-Creator (content mapped from API response) → Ender
```
Apirer fetches data, Parametrizer extracts fields from the structured response, File-Creator writes each result to disk.

**12. "Take screenshots and analyze them" (visual automation)**
```
Starter → Shoter → Image-Interpreter (images_pathfilenames='shoter_1') → Ender
```
Shoter captures the screen. Image-Interpreter can accept a Shoter pool name as input — it reads the Shoter's output directory to find the captured image.

**13. "Search Google and send results via Telegram" (search-notify pipeline)**
```
Starter → Googler (query='latest security advisories') → Parametrizer → Telegrammer (message mapped from search results) → Ender
```

**14. "Run an authorized Kali Linux assessment and branch on the result" (offensive-security pipeline)**
```
Starter → Kalier (action='health', server_url='http://127.0.0.1:5000')
        → Kalier (action='nmap', target='10.0.0.5', scan_type='-sCV', ports='1-1000')
        → Parametrizer → Kalier (action='gobuster', url mapped from the recon)
        → Forker (branch on {success}) → Ender
```
Kalier bridges to the MCP-Kali-Server (always set `server_url`; for a remote Kali box the user runs an SSH tunnel). Use **one `action` per Kalier node** and chain the natural pentest order: `health` (confirm the API + installed tools) → `nmap` recon → service enumeration (`gobuster` / `dirb` / `nikto` / `wpscan` / `enum4linux`) → optional exploitation (`metasploit` / `hydra`) → `john` for captured hashes. A **Parametrizer** copies one Kalier's `response_body` / `subject` into the next Kalier's `target` / `url` / `command`; a **Forker** branches the flow on `{success}` / `{return_code}` (e.g. exploit-on-success vs report-and-stop). Kalier ALWAYS triggers its `target_agents`, so the chain never strands. **AUTHORIZED TARGETS ONLY** — never wire Kalier against a host the user has not confirmed is in scope.

### Parametrizer Thinking Rule

When you design a flow with **Parametrizer**, think of it as a **strict single-lane queue between one source and one target**.

Use this mental model:

- The **source log is the queue**.
- Each complete structured output segment in that log is **one queue item**.
- Parametrizer processes **one queue item at a time**.
- The target agent runs **once per queue item**.
- Parametrizer does **not** parallelize those target runs.

Important design rules:

- Use Parametrizer only when structured output from one agent must be copied into another agent's `config.yaml`.
- One Parametrizer instance supports **exactly one source and exactly one target**.
- If one source must feed two different targets, use **two Parametrizers**, not one.
- Do not add extra Sleeper, Raiser, or Barrier agents just to serialize the items emitted by a single source. Parametrizer already performs that serialization internally.
- Do not assume Parametrizer consumes the whole source log at once. It reads only the **next complete unread segment**, runs the target for that segment, archives the target log as `<target_agent>_segment_<n>.log`, restores the target config, commits the source cursor, and then reads the next segment.
- If the source writes segments `A`, `B`, `C`, and `D` very quickly, Parametrizer still handles them in the order `A -> B -> C -> D`, one target run at a time.
- Parametrizer temporarily modifies the target `config.yaml`, but it always restores the original file from `config.yaml.bck` after each target run.
- Parametrizer also preserves the target outcome log of each run in numbered files such as `prompter_1_segment_1.log`, `prompter_1_segment_2.log`, and so on.
- Parametrizer is pause/resume safe. It stores progress in `reanim_<source_agent>.pos` and can recover without duplicating already completed target executions.

If you need **parallel fan-out**, **many targets from one source**, or **many sources merged into one target**, Parametrizer alone is not the answer. Compose multiple Parametrizers and other flow-control agents explicitly.

---

### Agent Contract / Flow Compiler Rule

Tlamatini now compiles Chat-created flows and ACP canvas snapshots through a backend agent contract registry before validation or start. When generating a flow:

- Use canonical template names and pool names only: `starter_1`, `executer_1`, `monitor_netstat_1`, etc.
- Do not embed absolute source-mode paths such as `C:/Development/...` or installed paths beside `Tlamatini.exe` in `.flw` output.
- Preserve Parametrizer mappings as flow artifacts and as `_parametrizer_mappings` in the Parametrizer node config so the compiler can regenerate `interconnection-scheme.csv`.
- Treat TeleTlamatini as a long-running remote chat ingress super-agent. It can trigger `target_agents` after each completed remote request, but it is not a normal Chat-wrapped tool and should not be used as a Parametrizer source unless a future version emits structured `INI_SECTION_*` segments.
- For Ender, `source_agents` are visual inputs, `target_agents` are the kill list, and `output_agents` are the cleanup/backup agents launched after termination.

This rule exists so the same flow works in both source mode and frozen installed mode.

---

## Pause, Resume & Reanimation Mechanics

Flows have three runtime states: **STOPPED**, **RUNNING**, and **PAUSED**. Understanding these transitions is critical for designing agents that behave correctly across interruptions.

### State Transitions

| From | To | Trigger | What Happens |
|------|----|---------|-------------|
| STOPPED | RUNNING | User presses **Start** | Fresh start: agents launch normally, logs are truncated, and no pause reanimation state is reused |
| RUNNING | PAUSED | User presses **Pause** | The current session's running agents are saved to `paused_agents.reanim`, their processes are killed, logs and `reanim*` state files are preserved, and all ACP LEDs switch to **yellow blinking** |
| PAUSED | RUNNING | User presses **Start** or **Pause** | Resume: agents are reanimated from `paused_agents.reanim` with `AGENT_REANIMATED=1`, then the pause file is deleted |
| RUNNING | STOPPED | User presses **Stop** | The ACP executes the Ender shutdown path, optional FlowBacker/Cleaner shutdown agents may run, and restart-state files are cleared for the next fresh start |
| PAUSED | STOPPED | User presses **Stop** | The pause/resume path is discarded, reanimation position files are cleared, and the next Start is treated as a fresh run |

### Pause (RUNNING → PAUSED)

1. The ACP captures the list of the current session's running agent processes.
2. It saves that list to `paused_agents.reanim` inside the active session pool directory.
3. It kills the running processes but does **NOT** erase logs or any existing `reanim*` state files.
4. The flow enters the **PAUSED** state and all canvas LEDs switch to **yellow blinking**.

### Resume (PAUSED → RUNNING)

1. The system loads the paused agent list from `paused_agents.reanim`.
2. It starts each paused agent with the environment variable `AGENT_REANIMATED=1`.
3. Each agent detects the env var and adjusts its startup behavior:
   - Does **NOT** truncate its log file (appends instead).
   - Logs `🔄 <agent_name> REANIMATED (resuming from pause)` as the first line after resume.
   - Loads existing `reanim*` state files (e.g., `reanim.pos` for file offsets, `reanim.counter` for counters).
4. After a successful resume, the system deletes `paused_agents.reanim` and returns the flow to **RUNNING**.

### Fresh Start (STOPPED → RUNNING)

1. No `AGENT_REANIMATED` env var is set.
2. Each agent truncates its own log file on startup (clean log).
3. Logs the standard `STARTED` message.
4. No `reanim*` state files are loaded — Ender cleaned them on the previous stop.

### Start Button When PAUSED

Pressing **Start** while the flow is PAUSED acts as **Resume** (identical to pressing Pause again). It does NOT perform a fresh start; it reanimates from saved state.

### Rules for Flow Designers

- **All agents have reanimation detection built in.** You do not need to add any special configuration for pause/resume support.
- **Long-running agents with file offset tracking** (Monitor-Log, Raiser, Forker, etc.) use `reanim.pos` to resume reading from the exact byte position where they were paused.
- **Counter agent** uses `reanim.counter` to preserve its count across pauses so loop iterations are not lost.
- **Ender clears all `reanim*` files on stop**, ensuring a clean slate for the next fresh start.
- **Pause preserves ALL `reanim*` files and logs.** This is the key difference between pause and stop — pause is non-destructive to state.
- **Stop while paused is not a resume.** Once the user stops a paused flow, the saved paused session is discarded and the next Start must be designed as a fresh run.
- When designing flows, assume that any agent may be paused and resumed at any point. Agents must be idempotent with respect to reanimation — resuming should produce the same behavior as if the agent had never been interrupted.

---

## Quick-Reference: Agent Capabilities at a Glance

Use this table to quickly decide which agent to use. The **Starts Others** column tells you whether this agent can chain to the next agent via `target_agents`.

| Agent | What It Does | Starts Others | Category |
|-------|-------------|:---:|----------|
| **pptxer** | Authors editable PowerPoint decks with media, charts, diagrams, and tables; 36 treatments (24 automatic + 12 explicit via `nuance`), 17 font pairings, measured full-text pagination, and saved/native layout audits. | YES | Action |
| **pdfer** | Composes a PDF from text/Markdown/HTML/images/PDFs; 24 explicit styles + 20 semantic themes, audited atelier layouts; mode=styles discovers the catalog without a PDF | YES | Action |
| **latexer** | Typesets LaTeX with mathematics, citations, 30 explicit styles and an eight-rung repair ladder. Compilation needs an installed TeX distribution; list_styles needs none. Route degraded/error results before delivery. | YES | Action |
| **netspeed_calculator** | Measures this machine's Internet connection WITH an error bar — download/upload/latency/jitter/loss/bufferbloat across several keyless providers, fused by a random-effects meta-analysis | YES | Action |
| **starter** | Entry point — launches the first agent(s) in the flow | YES | Control |
| **ender** | Terminates all listed agents and optionally launches FlowBacker/Cleaner | KILL+LAUNCH | Control |
| **stopper** | Stops specific agents without ending the entire flow | NO | Control |
| **sleeper** | Waits N milliseconds, then starts the next agent (use for delays/loops) | YES | Control |
| **croner** | Waits until a cron schedule fires, then starts the next agent | YES | Control |
| **raiser** | Watches a source agent's log for a keyword; starts next agent when found | YES | Routing |
| **forker** | Watches a source log for two keywords; routes to path A or path B | YES (A or B) | Routing |
| **asker** | Pauses for user choice (A or B), then routes accordingly | YES (A or B) | Routing |
| **counter** | Counts invocations; routes "less" or "greater" based on threshold | YES (L or G) | Routing |
| **or_gate** | Fires when ANY one of its 2 sources completes | YES | Logic |
| **and_gate** | Fires when BOTH of its 2 sources complete | YES | Logic |
| **barrier** | Fires when ALL N sources complete (generalized AND for N inputs) | YES | Logic |
| **executer** | Runs a shell command | YES | Action |
| **pythonxer** | Runs inline Python code | YES | Action |
| **prompter** | Sends a prompt to an LLM and logs the response | YES | Action |
| **summarizer** | Summarizes text/logs with an LLM (can start next agents) | YES | Action |
| **crawler** | Reads a page (by default exactly that page, optionally its links) over HTTP and analyzes it with an LLM; reports blocked/timeout instead of content | YES | Action |
| **googler** | Block- and hang-proof indexed-web search (plain HTTP first, then a real browser, then open knowledge sources, all under one deadline) with a structured Google-dork builder — finds FILES (PDF/EPUB/DOCX) as well as pages | YES | Action |
| **apirer** | Calls HTTP REST APIs | YES | Action |
| **gitter** | Runs git operations | YES | Action |
| **ssher** | Runs commands on remote hosts via SSH | YES | Action |
| **scper** | Transfers files via SCP | YES | Action |
| **dockerer** | Runs Docker commands | YES | Action |
| **kuberneter** | Runs kubectl commands | YES | Action |
| **pser** | Runs PowerShell commands | YES | Action |
| **jenkinser** | Triggers Jenkins jobs | YES | Action |
| **sqler** | Runs SQL queries (opens external window) | YES | Action |
| **mongoxer** | Runs MongoDB operations (opens external window) | YES | Action |
| **mover** | Moves/renames files | YES | Action |
| **deleter** | Deletes files | YES | Action |
| **shoter** | Whole-desktop screenshot (`all_screens: true` by default); also publishes the physical capture origin, image dimensions and monitor geometry so Mouser can map image pixels back to real screen pixels | YES | Action |
| **mouser** | Mouse only (never keyboard) — move/click/drag/scroll with an explicit `coordinate_space` (physical, desktop, window/client, normalized, screenshot-to-screen), window anchors and reference-image matching; `movement_type: inspect` reports cursor + monitor geometry without sending input | YES | Action |
| **keyboarder** | Keyboard only — literal Unicode text (`input_mode: text`, accents + emoji) or the quoted-text/key/chord sequence syntax, bound to one verified window and stopped on focus loss | YES | Action |
| **file_creator** | Creates files with specified content | YES | Action |
| **file_interpreter** | Reads and interprets file contents with an LLM | YES | Action |
| **file_extractor** | Extracts raw text from documents (PDF, DOCX, etc.) | YES | Action |
| **image_interpreter** | Analyzes images with a vision LLM | YES | Action |
| **j_decompiler** | Decompiles JAR/WAR files | YES | Action |
| **de_compresser** | Compresses or decompresses .gz / .7z / .zip / .tar.gz archives | YES | Action |
| **kyberkeygen** | Generates independent ML-KEM-1024 or ML-DSA-87 key pairs. Writes a public PEM and a private PKCS#8 protected by the current Windows account; returns file references, never secret bytes. | YES | Action |
| **kyberencryptor** | Encrypts a file in standard CMS AuthEnvelopedData using ML-KEM-1024, HKDF-SHA256, AES-256-KW and AES-256-GCM. Refuses an existing output. | YES | Action |
| **kyberdecryptor** | Decrypts and authenticates a CMS file with the matching protected ML-KEM-1024 private key. Writes plaintext only to the requested new output file. | YES | Action |
| **kybersigner** | Creates a detached CMS signature using ML-DSA-87 and SHA-512 signed attributes. A signer certificate is optional; no private key enters the log. | YES | Action |
| **kyberverifsign** | Verifies a detached CMS ML-DSA-87 signature and reports signature validity separately from trust in an explicitly supplied CA. It does not modify files. | YES | Action |
| **kybercertissuer** | Creates an ML-DSA-87 private CA certificate or issues an ML-DSA/ML-KEM X.509 leaf certificate. Checks issuer identity, validity and key usage; never installs trust silently. | YES | Action |
| **legacybufferkeys** | Creates Base64 keys solely for legacy buffer compatibility | YES | Action |
| **kyber_cipher** | Encrypts legacy test buffers | YES | Action |
| **kyber_decipher** | Decrypts legacy test buffers | YES | Action |
| **parametrizer** | Maps structured output from one agent into another's config | YES | Utility |
| **flowbacker** | Backs up the current session's logs and configs | YES | Utility |
| **monitor_log** | Monitors a log file continuously (long-running) | NO | Terminal |
| **monitor_netstat** | Monitors network connections continuously (long-running) | NO | Terminal |
| **emailer** | Sends email when a keyword appears in a source log | NO | Terminal |
| **recmailer** | Checks received emails (IMAP) | NO | Terminal |
| **notifier** | Shows desktop notification when keyword found | NO | Terminal |
| **telegrammer** | Sends OR receives a Telegram message via the official Telegram Bot API | YES | Action |
| **whatsapper** | Sends/receives through Meta Cloud by default; optional explicit `web` sends use the operator's personal WhatsApp account | YES | Action |
| **instant_messaging_doctor** | Diagnoses Telegrammer/Whatsapper tokens, contacts, templates, webhooks, and failure logs; emits Parametrizer-ready repair actions | YES | Action |
| **cleaner** | Deletes logs and PIDs for listed agents | NO | Terminal |
| **flowhypervisor** | LLM-powered flow health monitor (system agent) | NO | Monitoring |
| **teletlamatini** | Long-running Telegram bot that bridges authorized users into the full Multi-Turn + Exec Report Tlamatini chat | YES | Action |
| **acpxer** | Drives ONE external coding-agent CLI session (Claude / Codex / Gemini / Cursor / Qwen / etc.) from the canvas; emits `INI_SECTION_ACPXER` for multi-CLI relay | YES | Action |
| **unrealer** | Drives an Unreal Engine 5 editor via the Unreal MCP plugin's TCP socket (53-command surface: actors+screenshot, Blueprints, node graph, UMG widgets, input mappings, in-editor Python/console, level I/O, asset import, materials) | YES | Action |
| **blenderer** | Drives Blender via the official Blender MCP add-on socket (code-execution protocol; rich action catalog: execute_code, scene_info, get_objects, get_object_detail, blendfile_summary, create_object, delete_object, set_material, screenshot, render) | YES | Action |
| **stm32er** | Bridges the STM32 Template Project MCP server (stdio) to scaffold / author / build / flash / observe STM32F4 firmware — no STM32CubeIDE GUI. ZERO-CONFIG (auto-downloads + installs the MCP itself; user installs only STM32CubeIDE) with a fail-safe PREFLIGHT (validates compiler / CubeIDE / programmer / ST-LINK / device family and refuses rather than mis-build/flash — compile needs no board, flash needs a connected ST-LINK). ONE of 23 MCP tools per run via `action`, plus `serial_session` / `live_monitor` composites and the `bootstrap` / `validate` meta-actions; emits `INI_SECTION_STM32ER` | YES | Action |

## Decision Guide: Common Objectives → Recommended Patterns

Use these patterns to solve common flow design problems:

**1. "Run task A, then task B, then task C" (simple linear chain)**
```
Starter → Agent_A → Agent_B → Agent_C → Ender
```
Each agent's `target_agents` points to the next one. Simplest pattern.

**2. "Keep checking X every N seconds until Y happens, then alert" (polling loop with exception)**
```
Starter → Agent_A → Sleeper (N ms) → Agent_A  (loop)
                  ↘ Raiser (watches for "Y") → Notifier → Ender
```
Agent_A's `target_agents` contains BOTH Sleeper (for looping) and Raiser (for exception detection). Raiser watches Agent_A's log.

**3. "Process each result from agent A through agent B one at a time" (parametrized pipeline)**
```
Starter → Source_Agent → Parametrizer → Target_Agent → Ender
```
Parametrizer reads structured sections from Source_Agent's log and feeds them one-by-one into Target_Agent's config.

**4. "Do A and B in parallel, then C when both are done" (fork-join)**
```
Starter → Agent_A → AND_Gate → Agent_C → Ender
       ↘ Agent_B ↗
```
AND gate fires only when both Agent_A and Agent_B have completed.

**5. "Do A, then decide: if success do B, if failure do C" (conditional branching)**
```
Starter → Agent_A → Forker → [path A] Agent_B → Ender
                            → [path B] Agent_C → Ender
```
Forker watches Agent_A's log for two different keywords and routes accordingly.

**6. "Run task every day at 3 AM" (scheduled execution)**
```
Starter → Croner (cron='0 3 * * *') → Agent_A → Ender
```

**7. "Clean shutdown with log backup"**
```
... → Ender → FlowBacker → Cleaner
```
Ender kills all agents, FlowBacker saves the session, Cleaner deletes logs.

---

## Available Agents

Below is the complete list of agents you can use. For each agent, the **config parameters** show ALL fields that go in its config.yaml file.

### 1. Starter
- **Purpose**: Entry point of a flow. Starts all connected downstream agents.
- **Used for**: Initiating workflow execution. Every flow must begin with at least one Starter agent. It is the first agent that runs when the user presses the Start button on the canvas.
- **Aimed at**: Providing a single, clean entry point that launches the first agent(s) in a sequential chain. It should remain lean — avoid fanning out to many agents from a Starter.
- **Application example**: In a CI/CD pipeline flow, the Starter launches an Executer that pulls the latest code. In a monitoring flow, the Starter launches a Monitor-Log and its paired Raiser concurrently.
- **Pool name pattern**: `starter_<n>`
- **Starts other agents**: YES (all in target_agents)
- **Config parameters**:
  - `target_agents`: [] (downstream agents to start)
  - `exit_after_start`: true (exit after starting agents; set to true)

### 2. Ender
- **Purpose**: Terminates all agents listed in `target_agents` when the Stop button is pressed. Then launches agents in `output_agents` (typically Cleaners). Also auto-discovers any Cleaner agents in the pool and clears `reanim*` restart-state files for targets it successfully stops or finds already stopped.
- **Used for**: Gracefully shutting down an entire flow. It kills all running agents, resets their persistent restart state, and optionally triggers Cleaner agents to remove residual log and PID files.
- **Aimed at**: Providing a controlled, orderly termination mechanism so that flows can be stopped cleanly without orphaned processes or stale state files lingering between runs.
- **Application example**: In a deployment pipeline, after the Notifier confirms a successful deploy and the Telegrammer sends the notification, the Ender terminates all agents in the flow and launches a Cleaner to remove logs, leaving the system ready for the next deployment cycle.
- **Pool name pattern**: `ender_<n>`
- **Starts other agents**: NO (terminates agents; then launches output_agents like Cleaners)
- **Visual connections**: Arrows point FROM other agents TO the Ender (input connections). The Ender's only outgoing connections go to Cleaner agents via `output_agents`. Declare the intended predecessors explicitly; an Ender kill list never creates execution edges.
- **Config parameters**:
  - `target_agents`: [] (agents to KILL — list ALL agents in the flow except the Ender itself and any Cleaner. The Ender is the only agent allowed to have a Starter in its target_agents.)
  - `source_agents`: [] (graphical input connections only — these agents are visually connected to Ender's input on the canvas but are NEVER killed or started by the Ender.)
  - `output_agents`: [] (agents to LAUNCH after termination — typically Cleaner agents. These are the only OUTPUT connections from Ender.)

### 3. Raiser
- **Purpose**: Monitors source agent logs for a pattern and starts target agents when detected. This is the primary "bridge" agent that connects monitoring agents to action agents.
- **Used for**: Bridging the gap between passive monitoring agents (which do not start downstream agents) and active action agents. Raiser continuously polls upstream log files and fires when a specific text pattern appears.
- **Aimed at**: Enabling event-driven reactions within a flow. It is the standard mechanism to detect an exception or alert condition in a monitoring agent's log and trigger a response chain (notifications, commands, escalations).
- **Application example**: A Raiser watches a Monitor-Log agent's log for the pattern "EVENT DETECTED". When the Monitor-Log detects a critical error in a server log file, the Raiser picks up the outcome word and starts a Notifier to alert the user and an Executer to restart the failed service.
- **Pool name pattern**: `raiser_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `pattern`: "" (text string to detect in source agent logs — must match what the upstream agent writes)
  - `source_agents`: [] (upstream agents whose logs to monitor)
  - `target_agents`: [] (downstream agents to start when pattern is found)
  - `poll_interval`: 5 (seconds between log checks)

### 4. Monitor-Log
- **Purpose**: LLM-powered log file monitor. Watches a log file for keywords and writes `outcome_word` to its own log when detected. Does NOT start downstream agents. Pair with a Raiser to trigger downstream actions.
- **Used for**: Continuously watching any log file on the local system for specific keywords or semantically equivalent phrases. It uses an LLM to perform intelligent, case-insensitive, synonym-aware keyword matching that goes beyond simple string search.
- **Aimed at**: Detecting meaningful events (errors, warnings, state changes, deployment confirmations) in application or system log files and signaling them via an outcome word that downstream Raiser agents can act upon.
- **Application example**: Monitoring a GlassFish server.log for the phrase "NormasDRM was successfully deployed". When the LLM detects this event, it writes the outcome word to its own log, which a paired Raiser then picks up to trigger a Notifier alert and a Telegrammer message.
- **Pool name pattern**: `monitor_log_<n>`
- **Starts other agents**: NO
- **Config parameters**:
  - `llm.base_url`: "http://localhost:11434"
  - `llm.model`: "@config" (inherits this agent's dedicated Config → Models selection)
  - `llm.temperature`: 0.0
  - `target.logfile_path`: "monitor_log.log" (path to the log file to monitor — auto-configured by canvas connections)
  - `target.poll_interval`: 5
  - `target.recursion_limit`: 2000
  - `target.keywords`: "" (comma-separated keywords to detect in the log file — formulate based on the flow's objective)
  - `target.outcome_word`: "EVENT DETECTED" (word written to this agent's log when keywords are found — downstream Raisers should watch for this)
  - `target.max_read_bytes`: 32768
  - `target.context_lines`: 2
  - `system_prompt`: (Sometime you will need to modify the system_prompt, but always begin with the template below and modify the neccessary parts or add new instructions if needed)
```yaml
system_prompt: |
      You are a Log Monitoring Agent within the Tlamatini platform. Your job is to analyze pre-filtered log entries from a log file.
      
      Target Log File: {filepath}
      Target Keywords: {keywords}
      Outcome word: {outcome_word}

      Instructions:
      1. Call the tool 'check_log_file' to read new log entries.
      2. The tool returns ONLY lines that matched the target keywords (pre-filtered), with surrounding context lines.
      3. Analyze the returned lines. Classify the severity and summarize what happened.
      4. If the tool says "No new log lines found since last check.", say "No events found."
      5. **If the tool returns pre-filtered matches: output the phrase "{outcome_word}: " followed by the type of error and a brief summary of what happened.**

      CRITICAL — Keyword Matching Rules:
      - **Case-insensitive**: Keywords may appear in ANY combination of upper/lower case
        (e.g., "error", "Error", "ERROR", "eRrOr" all match the keyword "ERROR").
        Always perform case-insensitive comparisons when looking for keywords.
      - **Semantic synonym matching**: If a keyword or keyword phrase conveys a specific
        meaning, you MUST also detect lines that express the SAME meaning using
        different words or phrasing. For example:
        • "Failed to send email" also matches: "Email delivery failure",
          "Unable to dispatch mail", "Mail sending error", "SMTP send failed".
        • "Connection refused" also matches: "Unable to connect", "Connection rejected",
          "Host refused connection", "Cannot establish connection".
        • "Disk full" also matches: "No space left on device", "Insufficient disk space",
          "Storage capacity exceeded".
        Apply this semantic matching to ALL keywords — if the log line carries the same
        meaning as the keyword, treat it as a match regardless of the exact wording.
```

### 5. Monitor Netstat
- **Purpose**: LLM-powered network port monitor. Checks if a port is in a specific state and writes `outcome_word` to its own log when detected. Does NOT start downstream agents. Pair with a Raiser to trigger downstream actions.
- **Used for**: Continuously monitoring the state of a specific network port (e.g., LISTENING, ESTABLISHED, CLOSE_WAIT) using LLM-powered semantic matching. It polls the system's network connections and writes an outcome word when the target state is detected.
- **Aimed at**: Detecting when a service comes online, goes offline, or enters an unexpected network state. Paired with a Raiser, it enables automated responses to network-level events without writing custom scripts.
- **Application example**: Monitoring port 8080 for the state "LISTENING" to confirm that a web server has started after a deployment. When the port enters the LISTENING state, the Raiser triggers a Telegrammer to notify the ops team that the service is up.
- **Pool name pattern**: `monitor_netstat_<n>`
- **Starts other agents**: NO
- **Config parameters**:
  - `llm.base_url`: "http://localhost:11434"
  - `llm.model`: "@config" (inherits this agent's dedicated Config → Models selection)
  - `llm.temperature`: 0.0
  - `target.port`: "8080" (port number to monitor)
  - `target.poll_interval`: 5
  - `target.recursion_limit`: 2000
  - `target.keywords`: "LISTENING" (expected port state to detect — e.g., "LISTENING", "ESTABLISHED", "CLOSE_WAIT")
  - `target.outcome_word`: "EVENT DETECTED" (word written to this agent's log when state is detected)
  - `system_prompt`: (Sometime you will need to modify the system_prompt, but always begin with the template below and modify the neccessary parts or add new instructions if needed)
```yaml
  system_prompt: |
  You are a Netstat Monitoring Agent within the Tlamatini platform. Your job is to analyze ports and their states.
  
  Target Port: {port}
  Target Keywords: {keywords}
  Outcome words: {outcome_word}
  
  Instructions:
  1. Call the tool 'execute_netstat' to read ports and their states.
  2. If you see NO entries for port {port}, say "No port {port} found as active."
  3. **If you find an entry for port {port} in state {keywords}: output the phrase "{outcome_word}: " followed by the STATE of the port.**
  
  CRITICAL — Keyword Matching Rules:
  - **Case-insensitive**: Keywords may appear in ANY combination of upper/lower case
    (e.g., "listening", "Listening", "LISTENING" all match the keyword "LISTENING").
    Always perform case-insensitive comparisons when looking for keywords.
  - **Semantic synonym matching**: If a keyword or keyword phrase conveys a specific
    meaning, you MUST also detect entries that express the SAME meaning using
    different words or phrasing. For example:
      • "LISTENING" also matches: "Open", "Accepting connections",
        "Bound and waiting", "Awaiting connection".
      • "ESTABLISHED" also matches: "Connected", "Active connection",
        "Session active", "Link established".
      • "CLOSE_WAIT" also matches: "Closing", "Pending close",
        "Waiting to close", "Half-closed".
      • "TIME_WAIT" also matches: "Timed wait", "Waiting timeout",
        "Lingering connection".
    Apply this semantic matching to ALL keywords — if the port state carries the
    same meaning as the keyword, treat it as a match regardless of the exact wording.
```

### 6. Emailer
- **Purpose**: Monitors source agent logs for a pattern and sends email notifications. Does NOT start downstream agents.
- **Used for**: Sending email alerts via SMTP when a specific pattern is detected in an upstream agent's log. It supports TLS/SSL, multiple recipients (to/cc/bcc), customizable subjects and body templates, and optional log attachment.
- **Aimed at**: Providing email-based notifications for critical events detected in a flow, such as deployment failures, security alerts, or service outages, ensuring that responsible personnel are informed even when not actively watching the dashboard.
- **Application example**: An Emailer watches a Monitor-Log agent's log for "CRITICAL ERROR" and sends an email to the DevOps team with the error details and the attached server log, enabling rapid incident response.
- **Pool name pattern**: `emailer_<n>`
- **Starts other agents**: NO
- **Config parameters**:
  - `source_agents`: [] (upstream agents whose logs to monitor)
  - `pattern`: "" (text to detect in source agent logs — must match what the upstream agent writes)
  - `poll_interval`: 5 (seconds between log checks)
  - `smtp.host`: "smtp.gmail.com"
  - `smtp.port`: 587
  - `smtp.username`: "" (later configured by the user)
  - `smtp.password`: "" (later configured by the user)
  - `smtp.use_tls`: true
  - `smtp.use_ssl`: false
  - `email.from_address`: "" (later configured by the user)
  - `email.to_addresses`: [] (later configured by the user)
  - `email.cc_addresses`: [] (later configured by the user)
  - `email.bcc_addresses`: [] (later configured by the user)
  - `email.subject`: "[EMAILER ALERT] Pattern detected from {source_agent}" (later configured by the user)
  - `email.body`: (multiline template with placeholders — later configured by the user)
  - `email.attach_log`: false (later configured by the user)

### 7. Executer
- **Purpose**: Executes a shell command/script, then starts downstream agents.
- **Used for**: Running arbitrary shell commands or batch scripts on the local system as part of a workflow chain. It captures stdout/stderr, logs the result, and always triggers downstream agents regardless of success or failure.
- **Aimed at**: Automating any system-level operation that can be expressed as a shell command — starting/stopping services, running build tools, executing maintenance scripts, or invoking CLI utilities within a larger orchestrated pipeline.
- **Application example**: In a deployment flow, an Executer runs `asadmin stop-domain` to shut down a GlassFish application server before a Deleter cleans old files and another Executer restarts the domain with `asadmin start-domain`.
- **Pool name pattern**: `executer_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `script`: "" (shell command to execute — formulate based on the flow's objective)
  - `non_blocking`: false (if true, does not wait for the command to finish before triggering downstream)
  - `execute_forked_window`: false (if true, runs in a visible console window)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)

### 8. Pythonxer
- **Purpose**: Executes a Python script behind a STRICT correctness gate, then **ALWAYS triggers its downstream agents — no matter what** (success, a Ruff/syntax gate refusal, OR a runtime failure). Pythonxer never dead-ends a flow. The exit code (0 success / non-zero on any failure) drives only the LED and the Multi-Turn fix→re-ruff→retry loop — it does **NOT** gate whether downstream agents start.
- **Used for**: Running inline Python code within a flow for custom data processing, conditional logic, file comparison, or glue code between agents. Before any execution it (1) `compile()`-parses the script — an unparsable script is refused outright — and (2) validates it with Ruff: when `ruff_blocking` is true (the default), ANY Ruff finding ABORTS execution and Pythonxer returns non-zero with the findings logged. A failed gate or runtime error still triggers downstream.
- **Aimed at**: Embedding custom logic directly into a workflow without needing external script files. Because downstream ALWAYS fires, **conditional branching must be done by a downstream agent reading Pythonxer's result/log** (e.g. a Forker/Raiser on a marker the script printed), NOT by relying on Pythonxer to skip downstream on failure. Wire your own validation downstream if a step must only proceed on success.
- **Application example**: A Pythonxer reads a remote state file copied by an SCP agent, checks whether the content contains "GENERAL_STATE=0", and prints either "STATE_ZERO" or "STATE_CHANGED" — a downstream Raiser/Forker then branches the flow on that printed marker (not on Pythonxer's exit code).
- **WHEN NOT TO USE**: Do NOT use Pythonxer for tasks that have a specialized agent. See the **Agent Selection Priority Rules** section above. Specifically: do NOT use Pythonxer to analyze images (use Image-Interpreter), read documents (use File-Interpreter/File-Extractor), call APIs (use Apirer), crawl websites (use Crawler), run SQL (use SQLer), send prompts to LLMs (use Prompter), or create files (use File-Creator).
- **Pool name pattern**: `pythonxer_<n>`
- **Starts other agents**: YES (ALWAYS — on success, gate refusal, AND runtime failure; never gated)
- **Config parameters**:
  - `script`: "import sys\nprint('Hello!')\nsys.exit(0)" (Python code — formulate based on the flow's objective)
  - `execute_forked_window`: false
  - `ruff_blocking`: true (strict gate: a real Ruff failure ABORTS execution and returns non-zero — findings logged; set false to make Ruff advisory. Ruff absent/timeout fails open and the compile() syntax floor still runs.)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents — ALWAYS started after execution)

### 9. Sleeper
- **Purpose**: Waits for a specified duration then triggers downstream agents. Use for adding delays in a flow.
- **Used for**: Introducing timed delays between workflow steps. It is essential for building polling loops where an agent chain needs to wait before repeating (e.g., check-wait-repeat cycles).
- **Aimed at**: Controlling the pace of execution in continuous monitoring or retry loops, preventing resource overload from rapid-fire agent restarts, and allowing time-sensitive operations to complete before the next step begins.
- **Application example**: In a remote file monitoring loop, a Sleeper introduces a 25-second delay between SCP file transfers, creating a cycle: SCP → Pythonxer (check) → Sleeper (25s) → SCP → ... until a Raiser detects a state change and breaks the loop.
- **Pool name pattern**: `sleeper_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `duration_ms`: 5000 (wait time in milliseconds)
  - `target_agents`: [] (downstream agents to start after waiting)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)

### 10. Mover
- **Purpose**: Copies or moves files matching a pattern to a destination folder, then triggers downstream agents.
- **Used for**: Performing file copy or move operations using glob patterns. It supports recursive subdirectory scanning, file type exclusions, and can operate in immediate mode or wait for an event trigger from a source agent before executing.
- **Aimed at**: Automating file distribution tasks within deployment, backup, or data processing pipelines — such as copying build artifacts to deployment directories, moving processed files to archive folders, or distributing configuration files across environments.
- **Application example**: After an Executer restarts an application server, a Mover copies a freshly built WAR file from the project's build output directory to the server's autodeploy folder, then triggers a Monitor-Log to watch for the successful deployment confirmation.
- **Pool name pattern**: `mover_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `trigger_mode`: "immediate" (options: "immediate" = run now, "event" = wait for trigger_event_string in source logs)
  - `operation`: "copy" (options: "copy", "move")
  - `source_files`: ["C:/Temp/Source/*.txt"] (list of file glob patterns — formulate based on the flow's objective)
  - `destination_folder`: "C:/Temp/Dest" (formulate based on the flow's objective)
  - `recursive`: false (when true, scans subdirectories recursively for matching files)
  - `filetype_exclusions`: "" (comma-separated extensions and/or filenames to exclude, e.g. "exe, msi, .profile, main.cpp")
  - `source_agents`: [] (upstream agents — for canvas connection tracking and event monitoring)
  - `target_agents`: [] (downstream agents to start after file operation)
  - `trigger_event_string`: "EVENT DETECTED" (only used when trigger_mode is "event")
  - `poll_interval`: 5

### 11. Deleter
- **Purpose**: Deletes files matching a pattern, then triggers downstream agents.
- **Used for**: Removing files and directories that match glob patterns as part of a cleanup or preparation step. It supports recursive scanning, file type exclusions, and both immediate and event-triggered execution modes.
- **⚠️ SAFETY CONTRACT (fail-toward-safety — do NOT design around it)**: put the things to delete in `files_to_delete`, and use `target_path` ONLY as the working directory they resolve against. Wiping a whole tree requires `allow_directory_delete: true`. Deleter REFUSES (logging the reason and a `total_refused` count) for protected application directories by name (agent / agents / tlamatini / migrations / security / windows / system32 / users / python / …), for the working directory or any ancestor of it, for its own tree, and for git roots and drive roots. A refusal is the guard working as designed, NOT a flow error — it still starts `target_agents`, so branch on it with a Forker instead of trying to defeat it.
- **Aimed at**: Automating housekeeping tasks such as cleaning old log files, removing stale build artifacts, purging temporary data, or clearing deployment directories before a fresh install — all within a controlled, sequential workflow.
- **Application example**: In a deployment flow, a chain of five Deleter agents sequentially removes old server logs, application log directories, deployed application folders, autodeploy WAR files, and autodeploy status files — preparing a clean state before the new application is deployed.
- **Pool name pattern**: `deleter_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `trigger_mode`: "immediate" (options: "immediate", "event")
  - `target_path`: "" (the WORKING DIRECTORY relative `files_to_delete` entries are resolved against — it is **NOT** a delete target. `target_path: "<app>/Temp"` + `files_to_delete: ["*.tmp"]` deletes `<app>/Temp/*.tmp` and NEVER the `Temp` folder itself)
  - `files_to_delete`: ["*.tmp"] (list of files / folders / glob patterns — **this** holds the targets; formulate based on the flow's objective. Obey the Temp policy: scratch lives under the application's own `Temp` directory, never `C:/Temp` or `%TEMP%`)
  - `allow_directory_delete`: false (must be **true** to delete a whole directory tree; while false, a directory target is refused)
  - `recursive`: false (when true, scans subdirectories recursively for matching files)
  - `filetype_exclusions`: "" (comma-separated extensions and/or filenames to exclude, e.g. "exe, msi, .profile")
  - `source_agents`: [] (upstream agents — for canvas connection tracking and event monitoring)
  - `target_agents`: [] (downstream agents to start after deletion)
  - `trigger_event_string`: "EVENT DETECTED"
  - `poll_interval`: 5

### 12. Shoter
- **Purpose**: Capture the desktop as image evidence, with explicit physical capture geometry for downstream coordinate transforms.
- **Pool name pattern**: `shoter_<n>`; starts `target_agents` after the attempt.
- **Config**: `output_dir` (empty uses application Temp), `filename` (optional exact basename), `all_screens` (true by default), `target_agents`.
- **Output**: `INI_SECTION_SHOTER` includes `output_path`, `output_dir`, `filename`, `all_screens`, `coordinate_space`, `capture_left`, `capture_top`, `capture_width`, `capture_height`, `image_width`, `image_height`, `captured_at`, `monitors_json`, and `response_body`.
- Use `coordinate_space: screen` metadata only when capture geometry is proven. `unknown` is not usable for mouse mapping. Preserve the physical rectangle; after resize, supply the dimensions actually analyzed; after crop, adjust the physical rectangle. A screenshot can become stale before an action.
- Pair with Image-Interpreter for visual evidence. A screenshot alone neither locates a named control nor proves input succeeded.

### 13. Notifier
- **Purpose**: LLM-powered notification agent. Monitors source logs for patterns and shows desktop notifications. Can play sounds. Does NOT start downstream agents.
- **Used for**: Providing real-time visual and audible alerts to the user through the Tlamatini frontend. It monitors upstream agent logs for configurable string patterns and triggers browser-based notification dialogs with optional sound, custom detail captions, and the ability to shut down after the first match.
- **Aimed at**: Delivering immediate, human-readable notifications when critical events occur in a flow — such as deployment completions, error detections, or threshold breaches — so the operator can take informed action without constantly watching logs.
- **Application example**: After a Monitor-Log detects "NormasDRM was successfully deployed" in a server log, a Notifier displays a browser notification with the detail "The NormasDRM application WAR file has been successfully deployed" and plays an alert sound to catch the operator's attention.
- **Pool name pattern**: `notifier_<n>`
- **Starts other agents**: NO
- **Config parameters**:
  - `llm.base_url`: "http://localhost:11434"
  - `llm.model`: "@config" (inherits this agent's dedicated Config → Models selection)
  - `llm.temperature`: 0.1
  - `target.search_strings`: "" (text to detect in source agent logs — formulate based on what you want to be notified about)
  - `target.outcome_detail`: "" (additional descriptive text shown in the notification dialog below the detected pattern — use this to explain what the detection means in human-readable terms, e.g. "The remote server state file has changed from its baseline value. Immediate review recommended.")
  - `target.sound_enabled`: false (play a sound when pattern is detected)
  - `target.shutdown_on_match`: false (stop this agent after first match)
  - `target.poll_interval`: 2
  - `target.recursion_limit`: 1000
  - `source_agents`: [] (upstream agents whose logs to monitor)
  - `target_agents`: [] (for canvas connection tracking only — this agent does NOT start downstream agents)

### 14. Croner
- **Purpose**: Triggers target agents at a specific time (cron-like scheduling). Long-running — waits until the specified time, then starts downstream agents.
- **Used for**: Scheduling flow execution at a specific time of day. It remains alive and polls the system clock until the configured trigger time is reached, then starts all downstream agents and stays idle.
- **Aimed at**: Enabling time-based automation such as nightly builds, scheduled backups, timed report generation, or any operation that must occur at a predetermined hour without manual intervention.
- **Application example**: A Croner configured with `trigger_time: "02:00"` waits until 2:00 AM, then starts a Gitter agent that pulls the latest code, followed by a Dockerer that rebuilds and redeploys containers, and a Telegrammer that notifies the team of the nightly build result.
- **Pool name pattern**: `croner_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `trigger_time`: "" (time string in HH:MM format, e.g., "14:30")
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start at trigger_time)
  - `poll_interval`: 2 (seconds between time checks)

### 15. Stopper
- **Purpose**: Monitors source agent logs for patterns and TERMINATES those source agents when their pattern is detected. Long-running. Does NOT start downstream agents.
- **Used for**: Selectively killing individual agents based on their own log output. Unlike Ender (which terminates all agents at once), Stopper monitors each source agent's log for a specific pattern and terminates only that agent when its pattern is found.
- **Aimed at**: Implementing conditional agent termination within a running flow — for example, shutting down a monitoring agent once it has fulfilled its purpose, or killing a long-running process when it logs a completion or error message.
- **Application example**: A Stopper watches three parallel Executer agents for the pattern "TASK COMPLETE" in each one's log. As each Executer finishes its task and logs the completion message, the Stopper terminates it individually, cleaning up resources incrementally.
- **Pool name pattern**: `stopper_<n>`
- **Starts other agents**: NO
- **Config parameters**:
  - `patterns`: [] (list of patterns, one per source agent — MUST match the number of source_agents)
  - `source_agents`: [] (agents to monitor AND terminate when their pattern is found)
  - `output_agents`: [] (for canvas connection tracking only — this agent does NOT start downstream agents)
  - `poll_interval`: 2

### 16. Cleaner
- **Purpose**: Cleans up agent logs and PID files after an Ender terminates agents. Only accepts input from Ender. Do NOT manually connect Cleaner to Ender's target_agents — the Ender auto-discovers Cleaners via output_agents. Cleaner does not reset `reanim*` files; Ender handles that before launching Cleaner.
- **Used for**: Post-termination housekeeping. It deletes `.log` and `.pid` files for all agents listed in its configuration, leaving the pool directory clean and ready for the next flow execution.
- **Aimed at**: Ensuring that residual log and PID files from a completed flow run do not interfere with subsequent runs. It is always paired with an Ender and runs as the final step after all agents have been terminated.
- **Application example**: After an Ender terminates a 12-agent deployment pipeline, the Cleaner deletes all `.log` and `.pid` files for those 12 agents, ensuring that the next time the flow starts, there are no stale files that could cause false positives in pattern detection or process tracking.
- **Pool name pattern**: `cleaner_<n>`
- **Starts other agents**: NO
- **Config parameters**:
  - `agents_to_clean`: [] (list of agent pool names whose .log and .pid files should be deleted — auto-populated by Ender connection and checkbox dialog)
  - `cleaned_agents`: [] (pre-configured list of agent pool names to always clean on execution, regardless of Ender connections or dialog selections. Merged with `agents_to_clean` at runtime, no duplicates.)
  - `output_agents`: [] (agents to start after cleanup — canvas wiring only)

### 17. OR
- **Purpose**: Logical OR gate. Monitors two source agents for their respective patterns. Triggers target agents if EITHER Pattern 1 is found in Source 1 OR Pattern 2 is found in Source 2.
- **Used for**: Implementing inclusive logic in workflows where an action should be triggered when any one of two independent conditions is met. It continuously monitors two separate source agent logs for their respective patterns.
- **Aimed at**: Building decision flows that react to the first of multiple possible events — for example, triggering an alert when either a network failure or a disk space warning is detected, whichever comes first.
- **Application example**: An OR gate monitors a Monitor-Log agent for "DISK FULL" and a Monitor Netstat agent for "CONNECTION REFUSED". If either condition is detected, the OR triggers an Emailer to alert the sysadmin about the infrastructure issue.
- **Pool name pattern**: `or_<n>`
- **Starts other agents**: YES
- **Has TWO inputs**: source_agent_1 and source_agent_2
- **Config parameters**:
  - `source_agent_1`: "" (first input agent pool name)
  - `pattern_1`: "" (pattern to detect in source_agent_1's log)
  - `source_agent_2`: "" (second input agent pool name)
  - `pattern_2`: "" (pattern to detect in source_agent_2's log)
  - `target_agents`: [] (downstream agents to start when either pattern is found)
  - `poll_interval`: 2

### 18. AND
- **Purpose**: Logical AND gate. Monitors two source agents for their respective patterns. Triggers target agents ONLY if BOTH Pattern 1 is found in Source 1 AND Pattern 2 is found in Source 2.
- **Used for**: Implementing conjunctive logic where an action should only be triggered when two independent conditions are both satisfied. It uses a latched mechanism — once a pattern is detected in one source, it remembers it and waits for the other.
- **Aimed at**: Building safety-critical or confirmation workflows where two separate verifications must both succeed before proceeding — for example, both a database migration success and a health check pass must be confirmed before opening traffic.
- **Application example**: An AND gate monitors a Pythonxer agent for "DB_MIGRATED" and a Monitor Netstat agent for "PORT 8080 LISTENING". Only when both conditions are met — the database migration completed AND the service is up — does the AND trigger a Mover to copy the new configuration file into place.
- **Pool name pattern**: `and_<n>`
- **Starts other agents**: YES
- **Has TWO inputs**: source_agent_1 and source_agent_2
- **Config parameters**:
  - `source_agent_1`: "" (first input agent pool name)
  - `pattern_1`: "" (pattern to detect in source_agent_1's log)
  - `source_agent_2`: "" (second input agent pool name)
  - `pattern_2`: "" (pattern to detect in source_agent_2's log)
  - `target_agents`: [] (downstream agents to start when both patterns are found)
  - `poll_interval`: 5

### 19. Asker
- **Purpose**: Prompts the user to choose between Path A or Path B, then starts the corresponding agents. Interactive — requires user input at runtime.
- **Used for**: Introducing human decision points within an automated workflow. It pauses the flow and presents an A/B choice dialog in the frontend, with optional legend captions describing each option. The flow resumes along the path the user selects.
- **Aimed at**: Enabling human-in-the-loop workflows where certain decisions cannot or should not be automated — such as approving a production deployment, choosing between a rollback and a hotfix, or selecting which environment to target.
- **Application example**: After a Pythonxer detects a test failure, an Asker presents the operator with two choices: Path A "Apply hotfix and retry" (triggers a Gitter to pull a fix branch and redeploy) or Path B "Escalate to on-call" (triggers an Emailer to notify the on-call engineer).
- **Pool name pattern**: `asker_<n>`
- **Starts other agents**: YES (either target_agents_a or target_agents_b)
- **Has TWO outputs**: target_agents_a and target_agents_b
- **Config parameters**:
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents_a`: [] (Path A: agents to start if the user picks option A)
  - `target_agents_b`: [] (Path B: agents to start if the user picks option B)
  - `legend_path_a`: '' (optional caption displayed under the Path A button in the runtime choice dialog, e.g. "Apply hotfix and restart")
  - `legend_path_b`: '' (optional caption displayed under the Path B button in the runtime choice dialog, e.g. "Skip and escalate to on-call")

### 20. Forker
- **Purpose**: Monitors source logs for two patterns and auto-routes to Path A or Path B based on which pattern is detected first.
- **Used for**: Automatically branching a workflow based on log content, without human intervention. It continuously monitors upstream agent logs for two distinct patterns and routes to the corresponding path as soon as one is found.
- **Aimed at**: Building fully automated conditional flows where the outcome of a previous step determines the next action — for example, routing to a success path or a failure-recovery path based on an execution result.
- **Application example**: A Forker watches an Executer's log for "BUILD SUCCESS" (Path A) or "BUILD FAILED" (Path B). If the build succeeds, Path A triggers a Dockerer to deploy the new image. If it fails, Path B triggers an Emailer to notify the development team of the failure.
- **Pool name pattern**: `forker_<n>`
- **Starts other agents**: YES (either target_agents_a or target_agents_b)
- **Has TWO outputs**: target_agents_a and target_agents_b
- **Config parameters**:
  - `pattern_a`: "" (pattern to detect in source logs — if found, triggers Path A)
  - `pattern_b`: "" (pattern to detect in source logs — if found, triggers Path B)
  - `target_agents_a`: [] (Path A agents)
  - `target_agents_b`: [] (Path B agents)
  - `source_agents`: [] (upstream agents whose logs to monitor)
  - `poll_interval`: 2

### 21. Counter
- **Purpose**: Maintains a persistent counter that increments on each execution and routes to Path L (less than) or Path G (greater than or equal) based on comparing the counter against a configured threshold.
- **Used for**: Implementing retry-limited loops and threshold-based routing. The counter persists across flow restarts via a reanimation file and increments each time the agent executes. It routes to Path L while below the threshold and to Path G once the threshold is reached.
- **Aimed at**: Building flows that need to repeat an operation a fixed number of times before escalating or taking a different action — such as retrying a failed API call up to 5 times before sending an alert, or batching operations into groups of N.
- **Application example**: A retry loop uses Counter with threshold 3: the flow attempts an SSH deployment (Path L loops back via Sleeper), but after 3 failed attempts (Path G), the Counter routes to a Notifier that alerts the operator and an Ender that stops the flow.
- **Pool name pattern**: `counter_<n>`
- **Starts other agents**: YES (either target_agents_l or target_agents_g)
- **Has TWO outputs**: target_agents_l and target_agents_g
- **Config parameters**:
  - `initial_value`: 0 (initial counter value on first run or flow restart)
  - `threshold_value`: 10 (if counter < threshold -> Path L, else -> Path G)
  - `reanim.counter`: persistent counter state file (auto-reset when the flow is stopped by Ender)
  - `target_agents_l`: [] (Path L agents — started when counter < threshold)
  - `target_agents_g`: [] (Path G agents — started when counter >= threshold)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)

### 22. SSHer
- **Purpose**: SSH into a remote host and execute a command. Requires pre-configured SSH keys. Starts downstream on success.
- **Used for**: Executing shell commands on remote Linux/Unix hosts via SSH as part of a workflow. It connects using pre-configured SSH key authentication, runs the specified command, captures the output, and triggers downstream agents on success.
- **Aimed at**: Enabling remote server management within automated pipelines — such as restarting services, running maintenance scripts, checking system status, or executing deployment commands on production or staging servers without manual SSH sessions.
- **Application example**: In a multi-server deployment flow, an SSHer connects to a remote Kubernetes node and runs `kubectl rollout restart deployment/webapp`, then triggers a Monitor Netstat to verify the service is back up on port 443.
- **Pool name pattern**: `ssher_<n>`
- **Starts other agents**: YES (on success)
- **Config parameters**:
  - `user`: "root" (SSH username — later configured by the user)
  - `ip`: "192.168.1.100" (remote host IP — later configured by the user)
  - `script`: "echo Hello from remote" (shell command to execute on remote host — formulate based on the flow's objective)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start on success)

### 23. SCPer
- **Purpose**: SCP file transfer to/from a remote host. Requires pre-configured SSH keys. Starts downstream on success.
- **Used for**: Securely transferring files between the local system and a remote host via SCP protocol. It supports both send and receive directions and uses pre-configured SSH key authentication for passwordless operation.
- **Aimed at**: Automating file transfers within deployment, backup, or monitoring pipelines — such as pulling configuration files or state files from remote servers for local analysis, or pushing build artifacts to remote deployment targets.
- **Application example**: In a continuous state monitoring loop, an SCP agent periodically receives a `state.txt` file from a remote Kali Linux machine. A Pythonxer then analyzes the file content, and if a state change is detected, a Raiser triggers a Notifier alert.
- **Pool name pattern**: `scper_<n>`
- **Starts other agents**: YES (on success)
- **Config parameters**:
  - `user`: "root" (SSH username — later configured by the user)
  - `ip`: "192.168.1.100" (remote host IP — later configured by the user)
  - `file`: "" (file path to send/receive — formulate based on the flow's objective)
  - `direction`: "send" (options: "send", "receive")
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start on success)

### 24. Telegrammer
- **Purpose**: Sends OR receives a Telegram message via official Telegram surfaces only, then triggers downstream agents.
- **Used for**: Two-way Telegram messaging in a workflow chain. Bot mode uses a bot token from @BotFather; optional user-session mode uses official Telegram API credentials (`api_id`, `api_hash`, session) when private `@username` sends need a logged-in Telegram account. In `send` mode it delivers a message to a visible `@username`/`telegram.chat_id` and then triggers downstream agents; in `receive` mode it waits up to `rx_max_seconds` for an incoming Bot API update, logs it, and then triggers downstream agents. In either mode it fires once and exits.
- **Aimed at**: Providing mobile-friendly real-time notifications through Telegram (send) and Telegram-driven inbound automation (receive) for events like deployment completions, error alerts, status updates, or remote operator commands.
- **Application example**: After a Notifier confirms a successful application deployment, a Telegrammer (mode=`send`) sends "NormasDRM Deployed!!!" to the DevOps team's Telegram group; or a Telegrammer (mode=`receive`) waits for an incoming "DEPLOY NOW" command and then triggers a deployment pipeline.
- **Pool name pattern**: `telegrammer_<n>`
- **Starts other agents**: YES
- **Parametrizer source**: emits `INI_SECTION_TELEGRAMMER` with fields `mode`, `direction`, `chat_id`, `status`, `message_id`, and body=`response_body`.
- **Config parameters**:
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after sending/receiving)
  - `mode`: "auto" (options: "auto", "send", "receive")
  - `telegram.bot_token`: "" (REQUIRED — a bot token from @BotFather; later configured by the user)
  - `telegram.chat_id`: "" (target chat for send; later configured by the user)
  - `message`: "Hello from Telegrammer agent!" (message text for send — formulate based on the flow's objective)
  - `contact_name`: "" (OPTIONAL — a name from contacts.json; when set it is resolved to that person's Telegram handle and OVERRIDES chat_id)
  - `rx_max_seconds`: 60 (receive mode: max seconds to wait for an incoming message)
  - `rx_from_chat_id`: "" (OPTIONAL — restrict receive to a specific chat)
  - `rx_match`: "" (OPTIONAL — only accept incoming messages matching this pattern)

### 25. Whatsapper
- **Purpose**: Sends OR receives WhatsApp messages, defaulting to Meta's official Cloud API while allowing an explicit unofficial personal-number Web route, then triggers downstream agents.
- **Used for**: Two-way WhatsApp messaging in a workflow chain. `provider=cloud` (default) sends from the business number through Meta's official Graph API and owns all receive/webhook behavior. `provider=web` sends from the operator's own personal number through a persistent Playwright WhatsApp Web profile after a one-time headed QR login; it is unofficial, ignores templates, and carries account-ban risk. In either mode the agent fires once and exits.
- **Aimed at**: Reaching operators and stakeholders on the most ubiquitous messaging app on Earth (send) and enabling WhatsApp-driven inbound automation (receive) — ideal for on-call teams, managers, or anyone who needs to be reached via WhatsApp rather than email or desktop notifications.
- **Application example**: A Whatsapper (mode=`send`) sends a deployment-status message to the project manager's WhatsApp number after a successful deploy; or a Whatsapper (mode=`receive`) listens on its webhook for an incoming approval message and then triggers downstream actions.
- **Pool name pattern**: `whatsapper_<n>`
- **Starts other agents**: YES
- **Parametrizer source**: emits `INI_SECTION_WHATSAPPER` with fields `mode`, `direction`, `recipient`, `status`, `message_id`, and body=`response_body`.
- **Config parameters**:
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after sending/receiving)
  - `mode`: "auto" (options: "auto", "send", "receive")
  - `provider`: "cloud" (`cloud` = official business Cloud API; `web` / `me` = unofficial personal WhatsApp Web send; never switch silently)
  - `whatsapp.phone_number_id`: "" (REQUIRED — WABA number ID from WhatsApp Manager → API Setup; later configured by the user)
  - `whatsapp.access_token`: "" (REQUIRED — system-user permanent access token; later configured by the user)
  - `whatsapp.graph_base`: "https://graph.facebook.com" (Graph API base URL — rarely changed)
  - `whatsapp.api_version`: "v21.0" (Graph API version)
  - `whatsapp.to`: "" (recipient phone number in international format for send)
  - `whatsapp.verify_token`: "" (any string of your choice; Meta echoes it during webhook subscription)
  - `whatsapp.webhook_host`: "0.0.0.0" (receive mode: bind interface for inbound webhook listener)
  - `whatsapp.webhook_port`: 8765 (receive mode: TCP port the listener binds to)
  - `whatsapp.webhook_path`: "/wa-webhook" (receive mode: URL path Meta posts to)
  - `whatsapp.web.headless`: false (personal Web mode must show the QR/browser when login is needed)
  - `whatsapp.web.login_wait_seconds`: 120 (maximum first-login QR wait)
  - `whatsapp.web.settle_seconds`: 2.0 (post-send UI settle time)
  - `whatsapp.web.profile_dir`: "" (optional persistent profile override; blank uses the private per-install default)
  - `message`: "" (message text for send — formulate based on the flow's objective)
  - `contact_name`: "" (OPTIONAL — a name from contacts.json; resolved to that person's WhatsApp number, OVERRIDES whatsapp.to)
  - `template`: "" (OPTIONAL — name of a pre-approved message template to send instead of free text)
  - `template_language`: "en_US" (language code for the template)
  - `template_params`: [] (ordered parameter values to fill the template body)
  - `rx_max_seconds`: 60 (receive mode: max seconds to wait for an incoming message)
  - `rx_from`: "" (OPTIONAL — restrict receive to a specific sender)
  - `rx_match`: "" (OPTIONAL — only accept incoming messages matching this pattern)

### 26. Instant Messaging Doctor
- **Purpose**: Diagnoses official Telegram and Meta WhatsApp Cloud readiness, contacts, policy, and failures, then triggers downstream agents; it never silently replaces an explicitly selected WhatsApp Web session.
- **Used for**: Critical messaging preflight, exception branches after failed Telegrammer/Whatsapper sends, contact-book validation, readable Telegram `@username` reachability, Meta token/phone/template/webhook validation, and failure-log diagnosis.
- **Aimed at**: Making notification flows self-diagnosing so a downstream Parametrizer/Forker can branch on a clear repair summary instead of parsing raw API errors.
- **Application example**: Starter -> Instant Messaging Doctor (`platform='both'`, `contact_name='Angela'`, `retry_send=false`) -> Parametrizer (extract `{status}` and `{actions_required}`) -> Forker (ready vs operator_required) -> Telegrammer/Whatsapper or Notifier.
- **Pool name pattern**: `instant_messaging_doctor_<n>`
- **Starts other agents**: YES
- **Parametrizer source**: emits `INI_SECTION_INSTANT_MESSAGING_DOCTOR` with fields `platform`, `status`, `telegram_status`, `whatsapp_status`, `contact_status`, `repair_status`, `retry_status`, `actions_required`, and body=`response_body`.
- **Config parameters**:
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after diagnosis)
  - `mode`: "auto" (diagnose/preflight label)
  - `platform`: "both" (options: "both", "telegram", "whatsapp")
  - `contact_name`: "" (OPTIONAL — a name from contacts.json)
  - `message`: "" (OPTIONAL — text used only if `retry_send=true`)
  - `telegram.chat_id`: "" (OPTIONAL — readable `@username`, group/channel handle, or explicit route)
  - `whatsapp.to`: "" (OPTIONAL — recipient phone number in international format)
  - `template`: "" (OPTIONAL — WhatsApp approved template)
  - `template_language`: "en_US"
  - `template_params`: [] (ordered WhatsApp template parameter values)
  - `retry_send`: false (keep false for diagnosis-only flows; true only when an official API retry is allowed)
  - `ollama.model`: "deepseek-v4.1-flash:cloud" (LLM summary model)

### 27. RecMailer
- **Purpose**: Monitors an email inbox (IMAP) for keywords using LLM analysis. Long-running. Does NOT start downstream agents.
- **Used for**: Continuously monitoring an email inbox via IMAP for new messages that match configured keywords or phrases. It uses an LLM (via LangGraph StateGraph) to classify email content and logs matches with a configurable outcome word.
- **Aimed at**: Enabling email-driven automation where incoming emails trigger workflow actions. Paired with a Raiser, it can initiate automated responses to specific email patterns — such as processing support tickets, reacting to automated reports, or handling approval emails.
- **Application example**: A RecMailer monitors a shared ops@company.com inbox for emails containing "urgent" or "server down". When the LLM detects a match, it logs "PROCESSED", and a paired Raiser triggers an Executer to run diagnostics and a Telegrammer to notify the on-call engineer.
- **Pool name pattern**: `recmailer_<n>`
- **Starts other agents**: NO
- **Config parameters**:
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `poll_interval`: 3
  - `imap.host`: "imap.gmail.com" (later configured by the user)
  - `imap.port`: 993 (later configured by the user)
  - `imap.username`: "" (later configured by the user)
  - `imap.password`: "" (later configured by the user)
  - `imap.use_ssl`: true
  - `imap.folder`: "INBOX"
  - `llm.base_url`: "http://localhost:11434"
  - `llm.model`: "@config" (inherits this agent's dedicated Config → Models selection)
  - `llm.temperature`: 0
  - `keywords_or_phrases`: ["urgent", "alert"] (keywords to detect in emails — formulate based on the flow's objective)
  - `outcome_word`: "PROCESSED" (word written to this agent's log when keywords are found)

### 28. SQLer
- **Purpose**: Executes SQL scripts against a SQL Server database, then starts downstream agents.
- **Used for**: Running SQL operations (SELECT, INSERT, UPDATE, DELETE, DDL) against Microsoft SQL Server databases using pyodbc. It injects pre-connected `cursor` and `conn` objects into the execution scope so the script can execute queries directly.
- **Aimed at**: Automating database operations within deployment or data processing pipelines — such as running migration scripts, seeding test data, executing health-check queries, or extracting data for downstream processing by other agents.
- **Application example**: After a Gitter pulls the latest migration scripts, a SQLer executes them against the staging database, then triggers a Pythonxer that validates the migration by checking row counts and schema changes.
- **Pool name pattern**: `sqler_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `sql_connection.driver`: "{ODBC Driver 17 for SQL Server}" (later configured by the user)
  - `sql_connection.server`: "localhost" (later configured by the user)
  - `sql_connection.database`: "mydatabase" (later configured by the user)
  - `sql_connection.username`: "sa" (later configured by the user)
  - `sql_connection.password`: "" (later configured by the user)
  - `script`: "" (SQL script — formulate based on the flow's objective)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after SQL execution)

### 29. Mongoxer
- **Purpose**: Executes Python scripts against a MongoDB database using a pre-connected `db` object, then starts downstream agents.
- **Used for**: Running Python scripts that interact with MongoDB collections using a pre-injected `db` object. It handles connection setup, authentication, and provides full access to PyMongo operations within the script scope.
- **Aimed at**: Automating NoSQL database operations such as document insertion, aggregation pipelines, collection management, or data extraction as part of larger data processing or ETL workflows.
- **Application example**: A Mongoxer runs an aggregation pipeline on a `logs` collection to count error occurrences per service in the last 24 hours, stores the results in a `daily_report` collection, and then triggers a Prompter to generate a natural-language summary of the findings.
- **Pool name pattern**: `mongoxer_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `mongo_connection.connection_string`: "mongodb://localhost:27017/" (later configured by the user)
  - `mongo_connection.database`: "mydatabase" (later configured by the user)
  - `mongo_connection.login`: "" (later configured by the user)
  - `mongo_connection.password`: "" (later configured by the user)
  - `script`: "" (Python script using `db` object — formulate based on the flow's objective)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after script execution)

### 30. Prompter
- **Purpose**: Sends a configured prompt to an Ollama LLM and logs the response, then starts downstream agents.
- **Used for**: Querying a local Ollama LLM with a configured prompt and logging the full response. It produces structured output that can be consumed by a downstream Parametrizer to inject LLM-generated content into other agents' configurations.
- **Aimed at**: Incorporating AI-generated text, analysis, or decisions into automated workflows — such as generating reports, classifying data, producing summaries, writing configuration snippets, or making LLM-powered decisions that feed into subsequent pipeline steps.
- **Application example**: A Prompter sends the prompt "Generate a Kubernetes deployment manifest for a Node.js app with 3 replicas on port 3000" to a local LLM. A Parametrizer maps the response into a File-Creator that writes the manifest to disk, and a Kuberneter applies it to the cluster.
- **Pool name pattern**: `prompter_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `prompt`: "" (the prompt text to send to the LLM — formulate based on the flow's objective)
  - `llm.host`: "http://localhost:11434"
  - `llm.model`: "@config" (inherits this agent's dedicated Config → Models selection)
  - `target_agents`: [] (downstream agents to start after LLM response)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)

### 31. Gitter
- **Purpose**: Executes Git commands (clone, pull, push, commit, checkout, branch, diff, log, status) on a local repository, then starts downstream agents.
- **Used for**: Performing Git operations on local repositories as part of automated CI/CD or source control workflows. It produces structured content reports (`<git {command}> RESPONSE { ... }`) with stdout/stderr capture, and triggers downstream agents only on success (exit code 0).
- **Aimed at**: Automating version control tasks within deployment or integration pipelines — such as pulling the latest code before a build, cloning repositories for analysis, committing auto-generated files, or checking for changes between branches.
- **Application example**: A Gitter clones a remote repository, then a Pythonxer runs the test suite. If tests pass, another Gitter commits and pushes the changes, and a Telegrammer notifies the team. If tests fail, a Forker routes to an Emailer that alerts the developer.
- **Pool name pattern**: `gitter_<n>`
- **Starts other agents**: YES (on success, exit code 0)
- **Config parameters**:
  - `repo_path`: "" (absolute path to the local git repository)
  - `command`: "status" (git command: clone, pull, push, commit, checkout, branch, diff, log, status, custom)
  - `branch`: "main" (branch name for checkout command)
  - `commit_message`: "" (message for commit command)
  - `remote`: "" (URL for clone command)
  - `custom_command`: "" (raw git command when command is "custom")
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start on success)

### 32. Dockerer
- **Purpose**: Manages Docker containers and docker-compose operations, then starts downstream agents regardless of success or failure.
- **Used for**: Executing Docker and docker-compose commands (build, up, down, restart, stop, logs, ps, pull, and custom commands) as part of containerized deployment workflows. It includes a bulletproof fallback mechanism that retries with raw `docker` if `docker-compose` fails.
- **Aimed at**: Automating container lifecycle management within CI/CD and infrastructure pipelines — such as rebuilding images after code changes, restarting containers after configuration updates, pulling new images from registries, or checking container status as part of health monitoring.
- **Application example**: After a Gitter pulls the latest code, a Dockerer runs `docker-compose build` followed by `docker-compose up -d` to rebuild and redeploy the application containers. A Monitor Netstat then verifies the service port is LISTENING, and a Telegrammer confirms the deployment.
  - **Important Fallback Mechanism**: Dockerer is bulletproof. If `docker-compose` is attempted but fails (e.g. missing compose file), it will automatically try the raw `docker` equivalent (e.g. `docker-compose ps` -> `docker ps`). If a `custom_command` is provided without the `docker` prefix, it will automatically prepend `docker` as a fallback.
- **Pool name pattern**: `dockerer_<n>`
- **Starts other agents**: YES (always, regardless of exit code)
- **Config parameters**:
  - `command`: "ps" (docker command: build, up, down, restart, stop, start, exec, logs, ps, pull, custom)
  - `compose_file`: "" (absolute path to docker-compose file; leave empty to run standard `docker` commands)
  - `service_name`: "" (service name for compose commands)
  - `container_name`: "" (container name for direct docker commands)
  - `build_context`: "." (build context path)
  - `dockerfile`: "" (Dockerfile path, relative to build_context)
  - `image_tag`: "" (image name/tag for build or pull)
  - `extra_args`: "" (additional arguments to pass to the command)
  - `custom_command`: "" (raw command when command is "custom" — MUST include 'docker' or 'docker-compose' at the beginning, e.g., "docker images" or "docker-compose up -d")
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)

### 33. MCP Doctor
- **Purpose**: Diagnoses External MCP catalog entries and produces setup/readiness guidance before a flow or Multi-Turn chat tries to activate or call an unknown server.
- **Used for**: Inspecting imported MCP JSON, marketplace entries, mcp.so pages, Docker/NPX/UVX command specs, URL transports, placeholder secrets, missing runtimes, and catalog readiness without launching unknown servers.
- **Aimed at**: Building MCP onboarding flows where the first step is a safe diagnostic report, followed by human-approved setup, activation, and smoke testing.
- **Application example**: Starter -> MCP Doctor (`server_key: Redis`, `source_url: https://mcp.so/server/redis/modelcontextprotocol`) -> Parametrizer (extract `{status}`, `{transport}`, `{runtime}`) -> Forker (branch ready vs needs setup) -> Notifier.
- **Pool name pattern**: `mcp_doctor_<n>`
- **Starts other agents**: YES (after diagnosis, if `target_agents` are configured)
- **Config parameters**:
  - `server_key`: "" (optional External MCP server key; empty diagnoses the whole catalog)
  - `catalog_path`: "" (optional override path to `external_mcps.json`)
  - `source_url`: "" (optional marketplace/docs URL to include in the report)
  - `mode`: "diagnose" (diagnostic mode label for generated flows)
  - `include_catalog`: true (include catalog-level context)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)

### 34. PSer
- **Purpose**: Searches for a running process by a likely name using LLM-powered fuzzy matching, then logs the best match and starts downstream agents.
- **Used for**: Finding running processes by their common or colloquial names using LLM-powered semantic matching. It queries the system's process list and uses the LLM to identify the most likely match (e.g., "Paint" resolves to "mspaint.exe", "Chrome" to "chrome.exe").
- **Aimed at**: Enabling intelligent process discovery in automation flows where exact executable names are unknown or vary across environments — such as verifying that an application is running before proceeding, or finding a process to interact with via Mouser.
- **Application example**: Before a Mouser agent simulates mouse clicks on a paint application, a PSer confirms that "Paint" is running. If found, it triggers the Mouser; if not found, a Forker routes to an Executer that launches Paint first.
- **Pool name pattern**: `pser_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `likely_process_name`: "Paint" (the process name to search for — the LLM will semantically match it to the actual executable, e.g. "Paint" -> "mspaint.exe")
  - `llm.host`: "http://localhost:11434" (Ollama API endpoint)
  - `llm.model`: "@config" (inherits this agent's dedicated Config → Models selection) (LLM model to use for fuzzy matching)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after process lookup)

### 35. Kuberneter
- **Purpose**: Executes `kubectl` commands and logs the execution status, then starts downstream agents regardless of success or failure.
- **Used for**: Running Kubernetes operations (apply, get, describe, delete, logs, exec, port-forward, and custom kubectl commands) and logging the results. It produces structured output suitable for downstream consumption by Parametrizer or pattern detection by Raiser/Forker agents.
- **Aimed at**: Automating Kubernetes cluster management within CI/CD and infrastructure pipelines — such as applying deployment manifests, scaling workloads, checking pod status, reading container logs, or executing commands inside running containers.
- **Application example**: A Kuberneter runs `kubectl apply -f deployment.yaml` to deploy a new version, then another Kuberneter runs `kubectl rollout status` to check the rollout. A Forker watches the output for "successfully rolled out" or "rollout failed" and routes accordingly.
- **Pool name pattern**: `kuberneter_<n>`
- **Starts other agents**: YES (always, regardless of exit code)
- **Config parameters**:
  - `command`: "get" (kubectl command: apply, get, describe, delete, logs, exec, port-forward, apply-f, custom)
  - `namespace`: "default" (kubernetes namespace to apply the command)
  - `extra_args`: "pods" (additional arguments to pass to the command, e.g., 'pods', '-f deployment.yaml')
  - `custom_command`: "" (raw command when command is "custom" — MUST include 'kubectl' at the beginning, e.g., "kubectl get nodes")
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)

### 36. Apirer
- **Purpose**: Makes HTTP/REST API requests (GET/POST/PUT/DELETE) to any URL, logs response status, body, and latency, then starts downstream agents regardless of success or failure.
- **Used for**: Making HTTP requests to any REST API endpoint and logging the complete response (status code, body, headers, latency in milliseconds). It masks Authorization headers in logs for security and produces structured output (`<{url}> RESPONSE { ... }`) consumable by Parametrizer.
- **Aimed at**: Integrating external APIs into automated workflows — such as triggering webhooks, querying health endpoints, posting data to external services, checking API availability, or chaining API calls where the response feeds into subsequent agents via Parametrizer.
- **Application example**: An Apirer calls a REST API to check the current application version, then a Parametrizer extracts the version number from the response and injects it into a File-Creator that generates a version stamp file, followed by a Gitter that commits it.
- **Pool name pattern**: `apirer_<n>`
- **Starts other agents**: YES (always, regardless of HTTP response status)
- **Config parameters**:
  - `url`: "https://httpbin.org/get" (the URL to call)
  - `method`: "GET" (HTTP method: GET, POST, PUT, DELETE, PATCH)
  - `headers`: {} (map of HTTP headers to send, e.g., {"Authorization": "Bearer token"})
  - `body`: "" (request body for POST/PUT/PATCH — string or JSON object)
  - `expected_status`: 200 (expected HTTP status code — logs a warning if mismatch)
  - `timeout`: 30 (request timeout in seconds)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)

### 37. Jenkinser
- **Purpose**: Triggers Jenkins CI/CD pipeline builds and logs the trigger result, then starts downstream agents regardless of whether the trigger succeeded or failed.
- **Used for**: Triggering Jenkins pipeline builds via the Jenkins API with CSRF crumb support. It supports both simple and parameterized builds, logs the trigger result, and always starts downstream agents regardless of the build trigger outcome.
- **Aimed at**: Integrating Jenkins-based CI/CD pipelines into Tlamatini workflows — enabling automated build triggering after code changes, scheduled builds via Croner, or conditional builds triggered by Forker/Raiser based on detected events.
- **Application example**: After a Gitter pulls code and a Pythonxer confirms tests pass, a Jenkinser triggers a "production-deploy" Jenkins job with parameters `{version: "2.1.0", env: "prod"}`. A Forker watches the Jenkinser's log for success or failure and routes to a Notifier accordingly.
- **Pool name pattern**: `jenkinser_<n>`
- **Starts other agents**: YES (always, regardless of build trigger status)
- **Config parameters**:
  - `jenkins_url`: "http://localhost:8080" (Jenkins server URL)
  - `job_name`: "" (Jenkins job name to trigger)
  - `user`: "" (Jenkins username for authentication)
  - `api_token`: "" (Jenkins API token — leave empty, user fills in later)
  - `parameters`: {} (map of build parameters for parameterized builds)
  - `use_parameters`: false (force /buildWithParameters endpoint)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)

### 38. Crawler
- **Purpose**: Reads web pages via HTTP GET, captures full raw content (HTML, JavaScript, CSS, headers, meta tags, data attributes, API endpoints) or the visible text, and processes each page's content with an LLM using a configurable system prompt. By DEFAULT it reads exactly the given page (`crawl_type: page`); three range modes also walk its links, each analyzing the seed page itself first: small-range (same-domain links, not recursive), medium-range (all links cross-domain, not recursive), and large-range (all links cross-domain, recursive up to a configurable depth). It never hangs (every page and the whole run are time-bounded) and never passes a refusal off as content: a bot wall, CAPTCHA, 401/403/429 or timeout is reported as `status: blocked` / `timeout` and never reaches the LLM. It does not run JavaScript — for a page built by JavaScript use Playwrighter.
- **Used for**: Fetching and analyzing web content using LLM-powered processing. It captures the full raw page source (HTML, JS, CSS, headers, forms, endpoints) or plain text, and sends it to an LLM along with a configurable system prompt for deep technical analysis. Supports multi-page crawling across same-domain or cross-domain links.
- **Aimed at**: Enabling web intelligence and analysis workflows — such as competitive monitoring, security auditing of web applications, content change detection, API endpoint discovery, or extracting structured data from websites for downstream processing via Parametrizer.
- **Application example**: A Crawler fetches a competitor's product page in raw mode, processes it with an LLM prompt "List all API endpoints, JavaScript libraries, and form actions found in this page". The structured output is logged and a Parametrizer feeds key findings into a File-Creator that produces a technical analysis report.
- **Pool name pattern**: `crawler_<n>`
- **Starts other agents**: YES — ALWAYS, once the crawl ends, whether its pages succeeded or not (put a Forker on `{status}` to branch)
- **Config parameters**:
  - `url`: "" (URL to crawl)
  - `urls`: [] (OPTIONAL additional seed URLs crawled with the same settings — a YAML list or a comma/space-separated string. Lets a Googler dork hit-list, `content_mode: links_only`, flow straight in via the Parametrizer)
  - `system_prompt`: "" (multi-line prompt to send to the LLM along with the crawled content)
  - `content_mode`: "raw" (one of: raw, text — raw sends full HTML/JS/CSS source; text sends only visible text)
  - `include_headers`: true (include HTTP response headers in the LLM context, only applies to raw mode)
  - `crawl_type`: "page" (one of: page, small-range, medium-range, large-range; `single` / `single-page` / `page-only` / `one` / `seed` also mean page)
    - page: analyzes exactly the given URL(s) — the default, and what "read / summarize / analyze this page" means
    - small-range: the page itself, then all same-domain links on it (not recursively), each processed with the LLM
    - medium-range: the page itself, then ALL links on it regardless of domain (not recursively), each processed with the LLM
    - large-range: the page itself, then ALL links regardless of domain RECURSIVELY up to `depth` levels, each processed with the LLM
  - `include_seed`: true (range modes also analyze the seed page itself; false = the old links-only walk)
  - `depth`: 1 (recursive depth, only used when crawl_type is "large-range". depth=1 behaves like medium-range; depth=2 also processes links found in those linked pages, etc.)
  - Safety / politeness bounds:
    - `max_pages`: 25 (hard cap on TOTAL pages processed across all seeds/depth; 0 = unlimited)
    - `deadline_seconds`: 900 (the whole crawl stops cleanly at this wall-clock limit and says so; 0 = none)
    - `page_timeout_seconds`: 45 (hard wall-clock limit for ONE page — connect + headers + body; a server that never finishes is abandoned and reported as `timeout`; an explicit value is obeyed exactly)
    - `max_page_bytes`: 8000000 (at most this many bytes are read from one page; the cut is logged)
    - `request_delay_seconds`: 0 (delay between fetches — rate-limit / politeness)
    - `respect_robots`: false (honor each host's `robots.txt`, skipping Disallowed paths; per-host cached, fails OPEN if robots.txt can't be fetched)
  - `extract_recon`: false (scan each page's RAW source for emails, HTML comments, source-map references, and likely secrets / API keys; findings are saved to a `*_recon.txt` file AND prepended to the LLM context — the natural follow-through to a Googler dork sweep)
  - `llm.host`: "http://localhost:11434" (Ollama server URL)
  - `llm.model`: "@config" (inherits this agent's dedicated Config → Models selection) (Ollama model name)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)
- **Output (`INI_SECTION_CRAWLER`, one per analyzed page)**: `label`, `model`, `url`, `crawl_type`, `content_mode`, `status` (`ok` for an analyzed page), `http_status` (that page's HTTP code), and the LLM's analysis as the body (`response_body`). When NOTHING was analyzed, exactly ONE section is emitted whose `status` names the most telling failure (`blocked` > `timeout` > `unreachable` > `not_found` > `error` > `skipped`) and whose body begins "NOTHING WAS ANALYZED" — route it with a Forker on `{status}`; never pass that body onward as page content.

### 39. Summarizer
- **Purpose**: Two operating modes selected by config. **Polling mode** (default canvas behavior): continuously polls log files from `source_agents` and sends each log to an LLM with `system_prompt` to detect events; when the LLM response contains `[EVENT_TRIGGERED]`, starts all configured downstream target agents. **One-shot mode** (used by the chat tool `chat_agent_summarize_text`): when `input_text` is non-empty AND `source_agents` is empty, the agent bypasses the polling loop entirely, sends `input_text` directly to the LLM with the resolved prompt, emits exactly one `INI_SECTION_SUMMARIZER<<<` block (so Parametrizer / Exec Report consume it identically to a polling-mode result), and triggers `target_agents` whenever the summary is non-empty.
- **Used for**: Performing LLM-powered semantic analysis of agent log files to detect complex events that cannot be captured by simple string pattern matching, OR summarizing a verbatim block of text in a single shot from a chat-driven request.
- **Aimed at**: Enabling intelligent, context-aware event detection in workflows; one-shot mode also doubles as the canonical "summarize this text" tool for the LLM operator.
- **Application example (polling)**: A Summarizer monitors an Apirer's log with the prompt "Determine if the API response indicates degraded performance (latency > 2000ms or error rate > 5%)". When the LLM detects degraded performance, it outputs `[EVENT_TRIGGERED]` and the Summarizer starts a Notifier and a Telegrammer to alert the SRE team.
- **Application example (one-shot)**: After an ACPXer harvests a long transcript, the LLM calls `chat_agent_summarize_text` with `input_text='<full transcript>'` and `target_words=80`; the agent emits one INI_SECTION_SUMMARIZER block whose `response_body` carries the ~80-word digest, which a downstream Parametrizer pipes into a File-Creator or Telegrammer.
- **Pool name pattern**: `summarizer_<n>`
- **Starts other agents**: YES (polling: when `[EVENT_TRIGGERED]` is detected; one-shot: when the summary is non-empty)
- **Config parameters**:
  - `source_agents`: [] (upstream agents whose log files will be monitored — leave empty for one-shot mode)
  - `input_text`: "" (one-shot only — verbatim text to summarize. When non-empty AND `source_agents` is empty, the agent skips the polling loop)
  - `target_words`: 0 (one-shot only — soft target length. When >0 and no `system_prompt` is provided, a default summarization prompt is built from this number; ignored in polling mode)
  - `system_prompt`: "" (in polling mode: multi-line prompt instructing the LLM to emit `[EVENT_TRIGGERED]` / `[NONE]`. In one-shot mode: the prompt is used as-is. If left empty in one-shot mode, a default summarization prompt is built from `target_words`)
  - `llm.host`: "http://localhost:11434" (Ollama server URL)
  - `llm.model`: "@config" (inherits this agent's dedicated Config → Models selection) (Ollama model name)
  - `poll_interval`: 5 (seconds between log file polling cycles — ignored in one-shot mode)
  - `target_agents`: [] (downstream agents to start when an event is triggered or the one-shot summary is non-empty)

### 40. FlowHypervisor
- **Current contract**: use installed output-slot/lifecycle metadata for execution edges, including Counter branches and Parametrizer singular targets. Ender kill lists and passive/data dependencies are separate. Reload current configs, retain latest desktop receipts across log polls, and interpret `input_sent` as delivery only. Random movement and long typing follow configured duration/pacing, not a universal five-second deadline.
- **Purpose**: System-managed LLM-powered flow monitoring agent. Watches all running agents' processes and log files, uses an LLM to detect anomalies, and notifies the user with an "ATTENTION NEEDED" dialog. Automatically started and stopped by the system. Users can provide custom `user_instructions` to fine-tune supervision (e.g. dismiss known false positives, adjust sensitivity, add domain rules).
- **Used for**: Providing autonomous, LLM-powered supervision of an entire running flow. It reads all agents' processes and logs, builds an NxN connection matrix, and uses an LLM to detect anomalies such as stuck agents, unexpected crashes, infinite loops, or error cascades. It features dual-layer auto-stop (system polling + self-stop after idle cycles).
- **Aimed at**: Ensuring flow health and reliability without requiring the operator to manually watch every agent. It acts as an intelligent watchdog that understands the flow's behavior at a semantic level and alerts the user only when something genuinely needs attention.
- **Application example**: A complex 15-agent deployment pipeline has a FlowHypervisor running in the background. When an Executer gets stuck in an infinite retry loop, the FlowHypervisor detects the anomaly from the repeating log patterns and displays an "ATTENTION NEEDED" dialog in the frontend, alerting the operator before the issue cascades.
- **Pool name pattern**: `flowhypervisor` (Note: Only one instance allowed per flow, no cardinal number).
- **Starts other agents**: NO (System managed).
- **Config parameters**:
  - `llm.host`: "http://localhost:11434"
  - `llm.model`: "@config" (inherits this agent's dedicated Config → Models selection)
  - `llm.temperature`: 0.0
  - `monitoring_poll_time`: 10
  - `user_instructions`: "" (custom directives appended to the monitoring prompt)

### 41. Mouser
- **Purpose**: Send grounded mouse input using physical desktop geometry. `inspect` observes cursor/monitors without input.
- **Pool name pattern**: `mouser_<n>`; always notifies `target_agents`, including after a failed attempt.
- **Modes**: `inspect`, `random`, `localized`, `click`, `drag`, `scroll`, `click_at_window`, `locate_image`.
- **Coordinate fields**: `coordinate_space` = `screen` (default physical virtual-desktop pixels), `desktop` (offset from virtual origin), `normalized` ([0,1] desktop fractions), `window` (window-area pixels), `window_normalized`, or `screenshot`. Negative screen coordinates are valid on secondary monitors; monitor gaps and invalid points are refused.
- **Screenshot mapping**: supply `capture_left`, `capture_top`, `capture_width`, `capture_height`, `image_width`, `image_height`. Use Shoter's physical rectangle and the dimensions of the image actually analyzed. `screen_x = capture_left + x * capture_width / image_width`; likewise Y. Set Mouser's coordinate space to `screenshot`, not Shoter's metadata value `screen`. Cropping requires an adjusted physical rectangle; padded/stale images must not be guessed.
- **Movement/click fields**: `actual_position`, `ini_posx`, `ini_posy`, `end_posx`, `end_posy`, `button_click` (`none`, `left/right/middle`, `double-left/right/middle`), `total_time` for random movement, `scroll_amount`.
- **Window fields**: `window_title`, `window_handle`, `window_match_index` (-1 requires uniqueness), `window_area` (`client` default or `window`), `window_anchor` (`center`, corners, `titlebar`). Focus and ownership are checked. An anchor is a geometric point, not a semantic button locator.
- **Template fields**: `locate_image_path`, `locate_confidence`. Searches all monitors; rejects multiple distinct matches; optionally scope to a window. Templates must match the displayed scale.
- **Output**: actual `end_posx/end_posy`, `requested_posx/requested_posy`, `clicked`, `located_via`, `action_status`/`status`, coordinate space, desktop bounds, monitor JSON and HWND. `input_sent` is input delivery only; `observed` is inspection; `error` can mean partial changes. Failed actions exit nonzero. Observe before retrying.
- **Planning rule**: verify a target from current evidence before clicking and verify the requested application effect afterward. Do not invent a GUI-Manager node: it is design only. Serialize desktop actions in one session.

### 42. File-Interpreter
- **Purpose**: Reads and interprets document files (DOCX, PPTX, XLSX, PDF, TXT, TeX, CSV, HTML, RTF, JSON, YAML, XML, ODT, EPUB, and more), extracting text and optionally images, then logs structured output. In summarized mode, uses an LLM to produce a summary.
- **Used for**: Extracting text content from a wide range of document formats and logging it in structured `INI/END_FILE` blocks. It supports three reading modes: `fast` (text only), `complete` (text + image extraction), and `summarized` (text + LLM-generated summary). Supports wildcards for batch processing of multiple files.
- **Aimed at**: Automating document processing pipelines — such as ingesting reports for analysis, extracting data from spreadsheets, parsing configuration files, processing invoices, or feeding document content into downstream LLM agents (Prompter, Summarizer) for intelligent analysis via Parametrizer.
- **Application example**: A File-Interpreter reads all `*.pdf` files from a reports directory in `summarized` mode, generating LLM summaries for each. A Parametrizer then maps each summary into a Telegrammer that sends a digest notification to the management team, iterating through all processed documents.
- **Pool name pattern**: `file_interpreter_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `path_filenames`: "" (file path or wildcard pattern, e.g. "C:\temp\*.docx" or "D:\docs\report.pdf")
  - `reading_type`: "fast" (one of: "fast", "complete", "summarized")
  - `recursive`: false (when true, scans subdirectories recursively for matching files)
  - `filetype_exclusions`: "" (comma-separated extensions and/or filenames to exclude, e.g. "exe, msi, .profile, main.cpp")
  - `source_agents`: [] (upstream agents — for canvas connection tracking, informative only)
  - `target_agents`: [] (downstream agents to start after ALL files are processed)
  - `llm.host`: "http://localhost:11434" (LLM host, used only in summarized mode)
  - `llm.model`: "@config" (inherits this agent's dedicated Config → Models selection) (LLM model, used only in summarized mode)

### 43. Image-Interpreter
- **Purpose**: Non-deterministic agent that analyzes and interprets images through a TRIPLE-MODEL pipeline: `interpreter_model_1` (default mistral-large-4:cloud — forensic OCR/measurement) and `interpreter_model_2` (default gemma4:cloud — holistic context/people) analyze each image IN PARALLEL, each on its OWN dedicated Ollama connection; a BARRIER waits until BOTH interpretations have arrived; then `merging_model` (default deepseek-v4.1-flash:cloud) fuses them into ONE definitive report. Accepts wildcards, directory paths, or the pool name of a File-Interpreter agent as input. Converts each image to base64 and logs the merged report in structured INI_SECTION_IMAGE_INTERPRETER blocks (`file_path`, `interpreter_model_1/2`, `merging_model`, `status`, body = report). Can be strongly coupled with File-Interpreter.
- **Used for**: Deep image analysis — complete mockup/GUI element inventories (position % / size % / colors / fonts / verbatim text), full OCR, exhaustive people description with identity hypotheses, chart/diagram reading. It supports 12+ image formats and injects the image FILE NAME into ALL FOUR prompts as an identity clue (a file named after a person hints WHO appears in it). It can read images extracted by a File-Interpreter from documents (via pool name reference).
- **Aimed at**: Enabling visual intelligence in workflows — such as analyzing screenshots for UI verification, rebuilding mockups from a single image, interpreting charts and diagrams from reports, classifying product images, identifying people in photos, or verifying visual conditions on screen captures taken by Shoter.
- **Application example**: After a Shoter captures a screenshot of a dashboard, an Image-Interpreter analyzes it with prompt_user "Identify any error indicators, red alerts, or anomalous graphs in this monitoring dashboard". A Forker watches the output for "ANOMALY DETECTED" to decide whether to trigger an alert chain.
- **IMPORTANT — This is THE agent for image analysis.** If the user's objective involves interpreting, describing, classifying, or analyzing images, ALWAYS use Image-Interpreter. NEVER use Pythonxer to write vision API scripts — Image-Interpreter handles all of that internally (base64 encoding, parallel dual-model vision calls + merge, batch multi-image processing via wildcards, recursive folder scanning). One Image-Interpreter instance with `images_pathfilenames: "C:\Photos\*"` processes ALL images in a folder automatically.
- **Pool name pattern**: `image_interpreter_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `images_pathfilenames`: "" (wildcards, directory path, File-Interpreter pool name, or single file)
  - `recursive`: false (when true, scans subdirectories recursively for images)
  - `filetype_exclusions`: "" (comma-separated extensions and/or filenames to exclude, e.g. "svg, ico, thumbnail.png")
  - `interpreter_model_1`: "@config" (inherits `image_interpreter_model`) (parallel interpreter #1 — forensic OCR/measurement vision model)
  - `interpreter_model_2`: "@config" (inherits `image_interpreter_model_2`) (parallel interpreter #2 — holistic context/people vision model)
  - `merging_model`: "@config" (inherits `image_merging_model`) (fuses both interpretations once the barrier releases)
  - `prompt_interpreter_model_1`: engineered forensic-measurement prompt (FULL default ships in config.yaml; `{filename}` is replaced with the image file name)
  - `prompt_interpreter_model_2`: engineered holistic-context prompt (FULL default ships in config.yaml; `{filename}` supported)
  - `prompt_merging_model`: engineered merge/synthesis prompt (FULL default ships in config.yaml; `{filename}` supported)
  - `prompt_user`: the user's question — sent to BOTH interpreters (with the image) and to the merger (FULL default ships in config.yaml; `{filename}` supported)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after ALL images are processed)
  - `llm.host`: "http://localhost:11434" (Ollama-compatible API URL — shared by all three models, each call on its OWN connection)
  - `llm.token`: "" (optional bearer token for Ollama cloud)
  - `llm.token`: "" (optional bearer token for authentication)

### 44. File-Creator
- **Purpose**: Short-running infrastructure agent that creates a file with specified content (path + filename + extension, raw content), then triggers downstream target_agents regardless of whether the file creation succeeded or failed, then stops itself. Does NOT use any LLM.
- **Used for**: Creating files with specified content at a given path as part of a workflow. It writes the raw content to disk and triggers downstream agents regardless of the result, making it useful for generating configuration files, scripts, reports, or any text-based artifact programmatically.
- **Aimed at**: Enabling file generation within automation pipelines — such as creating deployment configurations, writing state files for inter-agent communication, generating scripts to be executed by Executer/Pythonxer, or producing reports from data gathered by upstream agents.
- **Application example**: A Prompter generates a Kubernetes deployment YAML via LLM. A Parametrizer maps the LLM response into a File-Creator that writes `deployment.yaml` to disk. Then a Kuberneter applies the manifest with `kubectl apply -f deployment.yaml` to deploy the service.
- **Pool name pattern**: `file_creator_<n>`
- **Starts other agents**: YES (always, regardless of file creation result)
- **Config parameters**:
  - `file_path`: "" (full path + filename + extension of the file to create)
  - `content`: "" (raw content to write into the file)
  - `append`: false (false = create or overwrite the file; true = ADD the content to the END of an existing file, creating it if missing - e.g. a chain of File-Creator nodes that builds one file step by step)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after file creation attempt)

### 45. File-Extractor
- **Purpose**: Short-running infrastructure agent that reads/loads one or more files (supports wildcards) and extracts their text content using the same file type support as File-Interpreter. For unknown file types, extracts printable strings (like the Linux `strings` command). Logs each file's content in the `INI_FILE/END_FILE` format, then triggers downstream target_agents regardless of extraction result, then stops itself. Does NOT use any LLM.
- **Used for**: Extracting raw text content from files without LLM processing. It supports the same wide range of document formats as File-Interpreter but operates deterministically (no LLM). For unknown file types, it falls back to extracting printable strings. It produces structured `INI_FILE/END_FILE` output blocks consumable by Parametrizer.
- **Aimed at**: Feeding file content into downstream agents for further processing — such as extracting configuration files for analysis by Pythonxer, loading data files for database insertion by SQLer/Mongoxer, or providing raw document content to Prompter/Summarizer for LLM-powered analysis via Parametrizer.
- **Application example**: A File-Extractor reads all `*.csv` files from a data directory. A Parametrizer iterates over each extracted file's content and injects it into a Mongoxer script that imports the CSV data into a MongoDB collection, processing all files sequentially.
- **Pool name pattern**: `file_extractor_<n>`
- **Starts other agents**: YES (always, regardless of extraction result)
- **Config parameters**:
  - `path_filenames`: "" (file path or wildcard pattern, e.g. `C:\data\*.txt`, `/tmp/report.pdf`)
  - `recursive`: false (when true, scans subdirectories recursively for matching files)
  - `filetype_exclusions`: "" (comma-separated extensions and/or filenames to exclude, e.g. "exe, msi, .profile, main.cpp")
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after extraction attempt)

### 46. LegacyBufferKeys
- **Purpose**: Reproduce the historical buffer format only for explicit compatibility requests. For standard key generation choose KyberKeyGen.
- **Structured output**: `INI_SECTION_LEGACYBUFFERKEYS` contains `public_key` and `private_key` as Base64 text. Both appear in the local legacy log. Use disposable fixtures only and keep private values out of chat.
- **Compatibility**: Kyber-Cipher and Kyber-DeCipher use the same legacy variant. These values cannot substitute for ML-KEM-1024, ML-DSA-87, CMS or protected key files.
- **Pool name pattern**: `legacybufferkeys_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `kyber_variant`: "kyber-768" (one of: kyber-512, kyber-768, kyber-1024)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after key generation)

### 47. Kyber-Cipher
- **Purpose**: Use only for explicitly requested legacy buffer tests with a matching Base64 `public_key` from LegacyBufferKeys. The historical format applies XOR with a SHAKE-256 stream and produces `encapsulation`, `initialization_vector` and `cipher_text`. Choose KyberEncryptor for authenticated file encryption.
- **Pool name pattern**: `kyber_cipher_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `kyber_variant`: "kyber-768" (one of: kyber-512, kyber-768, kyber-1024)
  - `public_key`: "" (Kyber public key in base64 format)
  - `buffer`: "" (plaintext to encrypt)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after encryption)

### 48. Kyber-DeCipher
- **Purpose**: Read historical buffers produced by Kyber-Cipher with the matching Base64 `private_key` from LegacyBufferKeys and the original variant. Treat the plaintext as unauthenticated. Use KyberDecryptor for standard CMS files.
- **Pool name pattern**: `kyber_decipher_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `kyber_variant`: "kyber-768" (one of: kyber-512, kyber-768, kyber-1024)
  - `private_key`: "" (Kyber private key in base64 format)
  - `encapsulation`: "" (Kyber encapsulation/ciphertext in base64 format)
  - `initialization_vector`: "" (legacy 16-byte initialization vector in Base64)
  - `cipher_text`: "" (encrypted data in base64 format)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after decryption)

### 49. Parametrizer
- **Current contract**: parser membership comes from the installed catalog (58 structured-output producers including Keyboarder and Terminater). LF/CRLF and empty values are preserved. Numeric/Boolean mappings use the existing target type; all mappings must succeed before write/start. Generated plans must include `_parametrizer_mappings` with valid `source_field` and `target_param` names. Interrupted Mouser/Keyboarder input is not automatically replayed; inspect application state before resolving that saved segment.
- **Purpose**: Short-running active utility interconnection agent that reads structured output segments from one source agent's log file and injects them into one target agent's `config.yaml` using `interconnection-scheme.csv`. It is a strict sequential queue processor: for each complete source segment it backs up the target config, applies the mappings, starts the target, waits for the target to finish, archives the target log into `<target_agent>_segment_<n>.log`, restores the original config, commits the source cursor, and only then moves to the next segment. Does NOT use any LLM.
- **Used for**: Safely passing data from one structured-output agent to another agent's configuration at runtime without race conditions. Parametrizer is the standard way to turn source log segments into repeated target executions while preserving both the target's original `config.yaml` and each target run's resulting log output.
- **Aimed at**: Building deterministic data-driven pipelines where one upstream agent emits multiple items and each item must drive one isolated target-agent run. Typical uses include processing each extracted file separately, encrypting multiple records one-by-one, or feeding each API response into a downstream agent without manual edits.
- **Application example**: A File-Interpreter processes 5 PDF documents and produces 5 structured output segments. A Parametrizer maps each document's extracted text into a Prompter's `prompt` field, starts the Prompter, waits for it to finish, restores the Prompter config, advances the source cursor, and then processes the next PDF. The result is 5 separate Prompter runs in strict order.
- **Pool name pattern**: `parametrizer_<n>`
- **Starts other agents**: YES (exactly one target agent, possibly multiple times)
- **Config parameters**:
  - `source_agent`: "" (the single upstream agent that produces structured output)
  - `target_agent`: "" (the single downstream agent whose config.yaml gets populated)
  - `source_agents`: [] (upstream agents — for canvas connection tracking, max 1)
  - `target_agents`: [] (downstream agents — for canvas connection tracking, max 1)
- **Special behavior**:
  - Only accepts input from agents that produce structured output (any agent that emits an `INI_SECTION_<TYPE>` block). The current full set (58) is: Torrenter, KyberKeyGen, KyberEncryptor, KyberDecryptor, KyberSigner, KyberVerifSign, KyberCertIssuer, ACPXer, Analyzer, APIrer, Arduiner, AudioPlayer, Blenderer, Camcorder, Crawler, De-Compresser, Discoverer, Editor, ESP32er, ESPHomer, File-Extractor, File-Interpreter, FlowCreator, Gitter, Globber, Googler, Grepper, Image-Interpreter, Instant Messaging Doctor, Kalier, Keyboarder, Kuberneter, Kyber-Cipher, Kyber-DeCipher, LegacyBufferKeys, LaTeXer, MCP Doctor, Mouser, NetSpeed-Calculator, Nmapper, PDFer, Playwrighter, PPTXer, Prompter, Recorder, Reviewer, Shoter, STM32er, Summarizer, Talker, Telegrammer, Terminater, Unrealer, Video-Analyzer, VideoPlayer, Whatsapper, Whisperer, Windower
  - Exactly one source and one target agent must be connected
  - The source log is treated as a queue of structured segments; Parametrizer reads only the next complete unread segment
  - The interconnection-scheme.csv file is created via a visual mapping dialog in the UI and can map whole fields or optional `{marker}` placeholders inside target strings
  - Before each target run, Parametrizer creates `config.yaml.bck`, then restores it after the target finishes
  - After each finished target run, Parametrizer copies the current target log into `<target_agent>_segment_<n>.log` so earlier segment outcomes are not overwritten by later ones
  - Progress is persisted in `reanim_<source_agent>.pos`, which stores the committed byte offset and in-flight stage for safe pause/resume
  - If paused before the target finishes, Parametrizer restores the backup and retries that same source segment on resume
  - If paused after the target finished but before the source cursor was committed, Parametrizer archives that finished target log, restores the backup, and advances the cursor on resume so the completed segment is not replayed
  - Parametrizer stops itself only when the source agent is no longer running and the source log has no more complete unread segments

### 50. FlowBacker
- **Purpose**: Short-running passive utility batch backing agent that copies the entire deployed session directory for the current flow into a configured target directory, preserving the full session-id folder structure. It overwrites any previous backup for that same session and then starts connected Cleaner agents.
- **Used for**: Creating full flow backups before cleanup. It is intended for shutdown or checkpoint workflows where the whole session folder, including every deployed agent directory, log, config, and state file, must be copied elsewhere before Cleaner runs.
- **Aimed at**: Preserving the exact runtime artifact tree of a flow for auditing, rollback, forensics, or external archival without changing the original session layout.
- **Application example**: An Ender kills the active flow, then launches a FlowBacker. FlowBacker copies the complete `pools/<session_id>/` directory tree to `D:\\flow_backups\\<session_id>\\`, overwriting the previous copy if it exists, and then starts one or more Cleaner agents to remove local logs and PID files.
- **Pool name pattern**: `flowbacker_<n>`
- **Starts other agents**: YES (Cleaner agents only)
- **Config parameters**:
  - `target_directory`: "" (root directory where the full session-id backup directory will be created)
  - `source_agents`: [] (upstream trigger agents for canvas connection tracking; can contain multiple agents)
  - `target_agents`: [] (downstream Cleaner agents to start after backup; can contain multiple agents)
- **Special behavior**:
  - Only accepts input from Starter, Ender, Forker, or Asker agents
  - Can only connect its output to Cleaner agents
  - Copies the complete deployed session directory, not just individual agent folders
  - If the destination session folder already exists, it is removed and recreated so the backup is a full overwrite
  - Refuses to back up into a directory inside the live session tree to avoid recursive self-copying

### 51. Barrier
- **Purpose**: Short-running passive utility flow-control agent that acts as a synchronization barrier. It waits for ALL configured source agents to start before triggering downstream target agents. Each source agent starts a separate barrier process ("input sub-process") that creates a flag file; the first arrival also becomes the "output sub-process" that polls until all flags are present, then fires.
- **Used for**: Synchronizing parallel branches in a flow. When multiple agents must all reach a certain point before the next stage can begin, Barrier ensures no downstream agent is started prematurely.
- **Aimed at**: Implementing join/rendezvous patterns in complex workflows where several independent agents must complete their startup before a common successor can proceed.
- **Application example**: Three parallel branches (executer_1, pythonxer_1, gitter_1) each have barrier_1 in their target_agents. When all three start barrier_1, the barrier detects all three flag files and then starts summarizer_1 connected to its output.
- **Pool name pattern**: `barrier_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `source_agents`: [] (upstream agents whose startup is awaited — auto-populated by canvas connections)
  - `target_agents`: [] (downstream agents to start once all source agents have checked in)
- **Special behavior**:
  - Each source agent starts a separate barrier process; coordination uses cross-process file-based locking
  - Flag files (`started_flag-<source>.flg`) track which sources have arrived
  - Only the output sub-process (the first arrival) deletes flag files and starts targets
  - Supports cyclic use: after firing, the barrier cleans up and is ready for the next cycle
  - On manual/direct start (no caller), cleans stale flags from previous runs

### 52. J-Decompiler
- **Purpose**: Short-running deterministic action agent that decompiles Java `.class`, `.jar`, `.war`, and `.ear` artifacts using the bundled `jd-cli` tool, then starts downstream agents.
- **Used for**: Turning compiled Java artifacts back into readable source trees inside a workflow. It can scan a directory or wildcard pattern, generate `.java` files beside `.class` files, and unpack archives into sibling directories containing the decompiled sources.
- **Aimed at**: Automating reverse-engineering and inspection tasks so later agents can review, package, move, summarize, or analyze the generated Java source code without manual decompilation steps.
- **Application example**: A Starter launches `j_decompiler_1` against `D:\\drops\\*.jar,*.war`. J-Decompiler decompiles each artifact into sibling source folders, logs the success/failure count, and then starts `file_interpreter_1` to process the generated `.java` output.
- **Pool name pattern**: `j_decompiler_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `directory`: `"C:\\Temp\\*.class,*.jar,*.war,*.ear"` (base directory or wildcard pattern describing which Java artifacts to decompile)
  - `recursive`: false (when true, expands the search through subdirectories)
  - `source_agents`: [] (upstream agents — informative canvas connection tracking only)
  - `target_agents`: [] (downstream agents to start after decompilation completes)
- **Special behavior**:
  - Accepts wildcard input patterns for `.class`, `.jar`, `.war`, and `.ear` files
  - For `.class`, writes the generated `.java` beside the original file
  - For `.jar`, `.war`, and `.ear`, creates a sibling directory named after the archive and decompiles recursively into it
  - Uses the bundled `jd-cli/` asset instead of calling the unified tool layer directly


### 53. De-Compresser
- **Purpose**: Short-running deterministic action agent that COMPRESSES or DECOMPRESSES an archive. The direction is inferred from the extensions: if `input` ends in `.gz`, `.7z`, `.zip`, `.tar.gz`, or `.gz.tar` the agent decompresses into the `output` directory; if `output` ends in those extensions the agent compresses `input` (a file or a directory) into `output`. Then starts every agent listed in `target_agents`.
- **Used for**: Packing and unpacking workflow artefacts inside a flow without dropping out to Executer + tar/zip CLIs. The supported archive families are GNU Zip (`.gz` — single file), universal ZIP (`.zip`), 7-Zip with LZMA/LZMA2 (`.7z`), and gzipped tar (`.tar.gz` / `.gz.tar`).
- **Aimed at**: Automating the "extract, then continue" or "produce a release archive, then ship it" steps that almost every release-pipeline flow needs.
- **Application example**: A Croner fires at 02:00, De-Compresser decompresses `incoming.zip` into `D:\staging\extracted` (read DE_COMPRESSER_PWD from env if `passwordless=false`), then starts `file_interpreter_1` to inspect the contents. A symmetric flow uses De-Compresser to *create* `D:\releases\bundle.tar.gz` from `D:\build\artifacts` before SCPer uploads it.
- **Pool name pattern**: `de_compresser_<n>`
- **Starts other agents**: YES (target_agents fires at end-stage regardless of success/failure — Raisers can branch on the SUCCESS=true|false field of the emitted `INI_SECTION_DE_COMPRESSER` block)
- **Config parameters**:
  - `input`: "" (file path for decompression; file OR directory for compression)
  - `output`: "" (directory path for decompression; archive file path for compression)
  - `passwordless`: true (when false the agent reads the password from the OS env var DE_COMPRESSER_PWD; a missing env var fails fast to the end-stage)
  - `source_agents`: [] (upstream agents — informative canvas tracking only)
  - `target_agents`: [] (downstream agents — fired in the end-stage even if the operation failed)
- **Special behavior**:
  - Compound `.tar.gz` / `.gz.tar` is detected BEFORE plain `.gz` so a tarball is never misclassified as a single-file gzip stream
  - For `.7z` the agent prefers the `7z` CLI (with `-mhe=on` for AES-encrypted headers) and falls back to `py7zr` if the CLI is not on PATH
  - For password-wrapped `.gz` / `.tar.gz` / `.zip`, the agent routes through `7z` when available (since those formats have no native stdlib encryption layer) and logs a warning when forced to fall back to an unencrypted artefact
  - Emits a Parametrizer-compatible `INI_SECTION_DE_COMPRESSER` block with `operation`, `extension`, `input`, `output`, `passwordless`, and `success` fields so downstream Parametrizer nodes can feed the outcome into the next agent's `config.yaml`

### 54. Keyboarder
- **Purpose**: Send Unicode text and key/chord sequences to a bound Windows window, checking foreground ownership during delivery.
- **Pool name pattern**: `keyboarder_<n>`; always notifies `target_agents`, including on failure.
- **Config**: `input_mode` = `sequence` (default) or `text`; `input_sequence` uses comma-separated keys/chords and quoted literal text; `text` is literal Unicode in text mode. `typing_interval_ms` paces text; `stride_delay` paces commands. `window_title`, `window_handle`, `window_match_index` (-1 requires uniqueness), `source_agents`, `target_agents`.
- Pin a verified HWND or unique title. If neither is supplied the initial foreground window is bound. The agent stops on focus theft and refuses initially held modifiers. It does not prove which child edit control is focused.
- Windows SendInput supports UTF-16 including surrogate pairs; held modifiers are released on failure. Key events do not establish application success.
- **Output**: `INI_SECTION_KEYBOARDER` includes `status`, `action_status`, `characters_sent`, `commands_sent`, `commands_total`, `window_handle`, `window_pid`, `backend`, `verification: input_delivery_only`, and body `response_body`. `input_sent` is delivery; `error` can follow partial input. Failure exits nonzero. Never automatically replay a failed/paused segment without observing its effect.
- **Example**: establish the desired window and edit field, use `input_mode: text` with the user's literal text, then inspect the resulting content. Handle save/close dialogs based on observed state and the user's intent; do not assume a particular localized accelerator or discard unsaved work by default.

### 55. Googler
- **Purpose**: Performs resilient indexed-web search, then either extracts readable text/raw HTML from the top N pages or returns the SERP URL/title list without fetching result bodies. Its structured dork builder compiles high-level fields into mechanically valid Google syntax. The whole run obeys ONE wall-clock deadline (`deadline_seconds`), so it can never hang a flow. Tier 0 asks six server-rendered routes over plain HTTP in parallel; Tier 1 opens real installed Chrome with a persistent profile across eight browser routes; Tier 2 answers from open knowledge sources (Wikipedia, arXiv, OpenAlex, Hacker News, GitHub, Internet Archive, Project Gutenberg). Off-topic ("poisoned") answers and CAPTCHA/anomaly/rate-limit walls are detected, refusing engines are rested on a cooldown ladder, and `search_status` reports the truth.
- **Used for**: Automated internet research, public indexed-file discovery, lawful/open-book and paper discovery, targeted site/date/title searches, and URL handoff to downstream download/extraction agents.
- **Aimed at**: Enabling search-driven workflows without relying on fragile operator spacing/capitalization: no space after operator colons, uppercase `OR`, parenthesized alternatives, double-quoted exact phrases, and no-space `-term` exclusions are enforced.
- **Application example**: Googler uses `preset: paper`, an exact topic, and `content_mode: links_only` to return open/institutional PDF URLs; Parametrizer maps each URL to Apirer for download, File-Extractor reads the file, and Summarizer produces the report.
- **Pool name pattern**: `googler_<n>`
- **Starts other agents**: YES
- **Config parameters**:
  - `query`: "" (freeform query preserved verbatim; hand-written operators still work, e.g. `intitle:"index of" site:example.com`)
  - `preset`: "" (fills only otherwise-empty fields; `book`, `book_public`, `paper`, `manual`, `docs`, `slides`, `sheets`, or `directory`. `book_public` uses public-domain/open libraries; `paper` uses open/institutional sources)
  - `filetypes`: [] / `filetype`: "" (one or many; several become `(filetype:epub OR filetype:pdf)`. Aliases: `ebook` -> epub/pdf/mobi/azw3; `book`; `docs`; `slides`; `sheets`; `text`; `code`; `data`. Bare, `filetype:`, and `ext:` forms normalize)
  - `sites`: [] / `site`: "" / `exclude_sites`: [] (several positive sites become `(site:a OR site:b)`; excluded sites become `-site:x`; `.edu`/`.gov` are valid)
  - `exact`: "" / `author`: "" (quoted phrases)
  - `intitle`: "" / `allintitle`: "" / `inurl`: "" / `allinurl`: "" / `intext`: "" / `allintext`: "" / `inanchor`: "" / `allinanchor`: ""
  - `or_terms`: [] (parenthesized uppercase-`OR` alternatives)
  - `around_terms`: [] / `around_distance`: 5 (two terms compiled as `x AROUND(n) y`)
  - `numeric_range`: "" (e.g. `2020..2026`; a single hyphen is normalized to `..`)
  - `before`: "" / `after`: "" (Google date operators)
  - `related`: "" / `cache`: "" / `define`: "" / `source`: "" (discovery/news operators)
  - `exclude`: [] (each term becomes `-term`; list or comma/space-separated string)
  - `allow_same_domain`: false (de-dup by full URL instead of domain; auto-enabled for a single `site:` operator or a parenthesized site-`OR` group)
  - `number_of_results`: 5 (top results; max 10 in `text`/`raw` mode, max 50 in `links_only`)
  - `deadline_seconds`: 120 (ONE wall-clock budget for the whole search + page fetch; every network call is bounded by it, so no engine can hang the flow)
  - `headless`: false (legacy switch, used only while `window_mode` is empty: false = `visible`, true = `headless`)
  - `window_mode`: "" (`visible` = a real Chrome window on screen; `offscreen` = a real window parked off-screen so it never covers the desktop; `headless` = no window, the most refusal-prone. Empty = decided by `headless`)
  - `browser_profile_dir`: "" (empty = Googler's own persistent Chrome profile under `%LOCALAPPDATA%\Tlamatini\googler\chrome-profile`, so consent choices survive like a returning visitor's; `none` = a fresh throw-away profile each run)
  - `captcha_wait_seconds`: 0 (0 = never wait. N > 0 with a visible window = when an engine shows a CAPTCHA, wait up to N seconds for a PERSON to solve it; Googler never solves one itself)
  - `open_sources`: true (Tier 2: when every web route refuses, answer from Wikipedia/arXiv/OpenAlex/Hacker News/GitHub/Internet Archive/Project Gutenberg and say so)
  - `engines`: [] (empty = Tier 0 plain HTTP, then Tier 1 browser routes `google`, `brave`, `bing`, `duckduckgo-html`, `yahoo`, `duckduckgo-lite`, `mojeek`, `startpage` in health-ledger order, then Tier 2; an explicit list skips Tier 0 and Tier 2; pin `[google]` when advanced Google-only date/proximity/range semantics must remain exact)
  - `attempts_per_engine`: 2 (bounded retries per browser route; a route that REFUSED is never re-asked in the same run; the answering engine is named in the log)
  - `render_thin_pages`: true (a result page that came back nearly empty over plain HTTP is re-rendered in the browser, time permitting)
  - `max_chars_per_result`: 200000 (cap on extracted text per result)
  - `result_json`: "" (optional path; when set, a machine-readable result file with `search_status`, the answering engine and every attempt is written atomically)
  - `content_mode`: "text" (`text` = readable page text; `raw` = HTML; `links_only` = SERP `url`+`title` without fetching pages. `links_only` is the correct mode for PDF/EPUB/file hunts; route URLs to Apirer, then File-Extractor/File-Interpreter)
  - `output_file`: "googler_results.txt" (file path to save search results)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after search completes)
- **Output fields** (Parametrizer-addressable): `url`, `title`, `status`, `content_length`, `engine`, `tier`, `search_status`, `response_body` (`status` is the per-result HTTP code; `search_status` is the whole search: `ok`, `no_matches`, `blocked`, `unreachable` or `timeout` — branch a Forker on it)
- **Responsible-use boundary**: Googler locates only publicly indexed URLs, never solves a CAPTCHA itself, and does not bypass access controls. Indexing is not a license; copyright, authorization, download, and use remain the operator's responsibility.
- **Direct-tool distinction**: the direct Multi-Turn `googler` tool accepts manual operators in its `query`; the structured fields above belong to this visual/pool-agent surface.
- **Fallback semantics**: Tier 0 asks DuckDuckGo HTML/Lite, Bing, Mojeek, Brave and Yahoo in parallel without launching a browser; the first RELEVANT answer wins (an off-topic answer is rejected as poisoned). Tier 1 runs only if Tier 0 found nothing relevant or an explicit `engines` list pins browser routes; Tier 2 (open knowledge sources) runs only when the web tiers found nothing and `open_sources` is on. `site:` and `filetype:` carry broadly, while `before:`/`after:`/`AROUND()`/numeric ranges are Google-specific. A non-Google fallback may return broader candidates; do not claim the answer came from Google when the log names another route.

### 56. TeleTlamatini
- **Purpose**: Long-running pure-bot agent that exposes the full Tlamatini chat (same Multi-Turn + Exec Report behavior as `agent_page.html`) over Telegram. It stays alive holding ONE persistent Tlamatini WebSocket (one HTTP login at startup, reused for every Telegram message — no per-message re-login overhead), password-gates each chat on first contact, and forwards every subsequent message straight into the local Tlamatini chat with `multi_turn_enabled=true` and `exec_report_enabled=true`. The user sees an editable "🔄 Working on it…" message that gets replaced in place by the assembled answer. After every completed request cycle, starts the configured `target_agents`. **Bot mode only** — the Telegrammer agent covers direct Telegram send/receive; do not give TeleTlamatini a `listen_chat` field.
- **Used for**: Letting an authorized Telegram user drive Tlamatini end-to-end without opening the browser UI; fast OpenClaw-style fire-and-go remote operation of Multi-Turn flows; mobile triage with full Exec Report visibility.
- **Aimed at**: Treating Tlamatini as a remote, password-protected chat operator reachable from anywhere — fast enough for "what's my CPU usage?" turnaround.
- **Application example**: An on-call engineer DMs the bot with the configured password, then sends "deploy the staging branch and notify the team". TeleTlamatini forwards the request into the persistent Tlamatini WS with Multi-Turn + Exec Report enabled, waits for the assembled answer (which includes per-agent operation tables for Gitter, Dockerer, Telegrammer, etc.), strips the HTML, and edits the status message into the readable result.
- **Pool name pattern**: `teletlamatini_<n>`
- **Starts other agents**: YES (starts `target_agents` after every completed user request cycle)
- **Config parameters** (slim — old `access.*` text overrides, `telegram.listen_chat`, `llm.*`, and `poll_interval` were removed; the agent reads them only for backward-compat warnings):
  - `telegram.api_id` / `telegram.api_hash` / `telegram.bot_token` (REQUIRED — bot_token from @BotFather)
  - `password`: "" (single string the Telegram user must supply on first contact; empty disables the gate)
  - `tlamatini.base_url`: "http://127.0.0.1:8000" (HTTP login endpoint; `ws_url` is auto-derived)
  - `tlamatini.username` / `tlamatini.password`: Tlamatini Django credentials this agent logs in with
  - `tlamatini.multi_turn_enabled`: true (always send chat with Multi-Turn enabled so tools can fire)
  - `tlamatini.exec_report_enabled`: true (request the per-agent Exec Report tables in every answer)
  - `tlamatini.response_idle_timeout` / `tlamatini.total_timeout` (seconds; how long to wait for a single answer)
  - `completeness_check.enabled`: false (when true, runs an Ollama-backed clarification gate before forwarding — adds 2-30 s per message; default OFF for fire-and-go)
  - `completeness_check.host` / `completeness_check.model` / `completeness_check.instruction`
  - `source_agents`: [] (upstream agents — informative / canvas connection tracking)
  - `target_agents`: [] (downstream agents started after every completed user request cycle)

### 57. ACPXer
- **Purpose**: Drives ONE ACPX session lifecycle from the visual canvas. ACPX (Agent Communication Protocol eXtension) is Tlamatini's runtime for spawning **external coding-agent CLIs** — Claude Code, Codex, Gemini CLI, Cursor agent, Qwen Code, Kiro, Kimi, iFlow, Kilocode, OpenCode, Pi, Factory Droid, GitHub Copilot CLI, or any custom CLI — as out-of-process child processes, talking to them over stdin/stdout, and harvesting their output. ACPXer brings that mechanic into the visual workflow designer: one ACPXer node = one external-CLI session (spawn → dispatch task → drain transcript with transport-aware idle/timeout/grace rule → harvest last-assistant text → graceful kill). It writes a NDJSON transcript to `<agent_dir>/transcript.ndjson` (same format as `agent_transcript_path` in the LLM `acp_*` tools, so transcripts are interchangeable). It emits an atomic `INI_SECTION_ACPXER<<<` block whose `response_body` is the last-assistant text — meaning a Parametrizer can pipe the answer of one ACPXer into the `task` field of another for **multi-CLI relay flows built visually**.
- **Used for**: Building visual workflows that bridge Tlamatini to external coding-agent CLIs without writing prompts in the chat UI; multi-CLI relay (claude → gemini → cursor) drawn as a chain on the canvas; long-running scheduled flows that drive an external CLI on a Croner trigger; pipelines that hand a transcript to a Summarizer / File-Creator / Notifier triplet.
- **Aimed at**: Letting non-LLM-driven flows include external coding agents as first-class participants. The LLM-driven path uses `acp_spawn` / `acp_send_and_wait` / `acp_relay` / `acp_kill` tools in Multi-Turn mode; ACPXer is the canvas-driven counterpart of that surface.
- **Application example**: A Croner fires at 02:00 → ACPXer (agent_id=`claude`, task=`"Audit yesterday's git diff for security regressions and write a 5-bullet report"`) → Parametrizer copies its `response_body` into a downstream ACPXer (agent_id=`gemini`, task=`"Critique this audit and add anything you'd flag"`) → File-Creator writes the combined output → Telegrammer DMs the on-call. Zero LLM operator turns; the entire multi-CLI pipeline runs unattended.
- **Pool name pattern**: `acpxer_<n>`
- **Starts other agents**: YES (starts `target_agents` after the session ends, regardless of success or failure — so a downstream Raiser can branch on the failure mode)
- **Config parameters**:
  - `agent_id`: "claude" (which external CLI to spawn — see registry below for built-in IDs)
  - `command`: "" (optional explicit command override; empty = use the registry default for `agent_id`. Use this when the CLI is at a non-PATH location, e.g. `"C:/Users/me/AppData/Roaming/npm/claude.cmd"`)
  - `task`: "" (REQUIRED — the prompt sent to the child. For `oneshot-prompt` agents the prompt is passed as a CLI argument behind `-p`/`--prompt`; for `json-acp` / `tui-repl` agents it is written to stdin. For relayed flows, leave empty in the .flw and let Parametrizer fill it from an upstream ACPXer's `response_body`)
  - `mode`: "session" (`session` keeps stdin open after dispatch; `one-shot` closes stdin so the child reads-once-and-exits — needed for some legacy TUIs. Ignored by `oneshot-prompt` transport because each turn is its own fresh process)
  - `cwd`: "" (working directory for the spawned child; empty = inherit from this agent)
  - `idle_seconds`: 0 (drain idle window in seconds; 0 = use registry default — `oneshot-prompt` agents get 10 s, `json-acp` agents 6 s, `tui-repl` agents 2 s)
  - `timeout_seconds`: 0 (hard drain timeout backstop; 0 = use registry default — `oneshot-prompt` agents get **180 s** because LLM answers can take >2 minutes, `json-acp` agents 45 s, `tui-repl` agents 8 s)
  - `startup_grace_seconds`: 0 (suppress idle rule for the first N seconds after spawn; 0 = registry default — 2 s for `oneshot-prompt`, 12 s for `json-acp`, 3 s for `tui-repl`)
  - `source_agents`: [] (upstream agents — Parametrizer or anything that sets `task` before ACPXer runs)
  - `target_agents`: [] (downstream agents started after the session ends)
- **Built-in `agent_id` registry** (mirrors `agent/acpx/agent_registry.py` — any other id falls through to a `tui-repl` profile):
  - `oneshot-prompt` transport (re-spawn per turn with prompt as CLI arg, capture stdout to EOF — **the only transport that reliably captures TUI agents' answers on Windows**): `claude` (`-p`), `cursor` (`-p`), `gemini` (`-p`), `qwen` (`-p`), `codex` (`exec` subcommand)
  - `json-acp` transport (drains until `{"done": true}`): `tlamatini` (self-host)
  - `tui-repl` transport (interactive REPL; drains on idle — kept for CLIs whose one-shot flag is unknown): `kiro`, `kimi`, `iflow`, `kilocode`, `opencode`, `pi`, `droid`, `copilot`
- **Output section** (consumed by Parametrizer): `INI_SECTION_ACPXER<<<` with KV header (`agent_id`, `session_id`, `transport`, `settle`, `transcript_path`) and body = `response_body` (= last-assistant text). Parametrizer source-output fields: `['agent_id', 'session_id', 'transport', 'settle', 'transcript_path', 'response_body']`.
- **Common ACPXer flow patterns**:
  - **Single-shot CLI run**: `Starter -> ACPXer(agent_id, task) -> File-Creator -> Notifier -> Ender`
  - **Visual multi-CLI relay**: `Starter -> ACPXer(claude) -> Parametrizer -> ACPXer(gemini) -> Parametrizer -> ACPXer(cursor) -> File-Creator -> Ender` (the most powerful pattern — three different LLMs argue back and forth, each adding their own pass)
  - **Scheduled audit**: `Croner(02:00) -> ACPXer(claude, audit prompt) -> Summarizer -> Telegrammer -> Ender`
  - **Branching on CLI failure**: `Starter -> ACPXer -> Forker (settle=='timeout' vs 'done') -> [retry path] / [success path] -> Ender`

### 58. Unrealer
- **Purpose**: Drives an Unreal Engine 5 editor instance via the Unreal MCP plugin's TCP socket protocol (default 127.0.0.1:55557 — the plugin must already be running inside UE5). Sends one JSON command per execution (`{"type": <command>, "params": {...}}`) and captures the full Unreal response into an `INI_SECTION_UNREALER` block so Parametrizer can route specific fields into downstream agents. Triggers `target_agents` on success OR error so the flow can branch on the section's `status` / `error` fields. The recommended plugin is Tlamatini's own extended Unreal MCP fork (the Unreal Engine MCP modified specifically for this system) at `https://github.com/XAIHT/XaihtUnrealEngineMCP.git`, a drop-in built on upstream `chongdashu/unreal-mcp` that ships the full 53-command surface.
- **Used for**: Unattended manipulation of an Unreal Engine 5 project. Forwards any command the connected plugin build exposes; the extended Unreal MCP surface is 53 commands across nine categories: actor manipulation (`get_actors_in_level`, `find_actors_by_name`, `spawn_actor`, `create_actor`, `delete_actor`, `set_actor_transform`, `get_actor_properties`, `set_actor_property`, `spawn_blueprint_actor`, `focus_viewport`, `take_screenshot`), Blueprint creation and editing (`create_blueprint`, `add_component_to_blueprint`, `set_static_mesh_properties`, `set_component_property`, `set_physics_properties`, `compile_blueprint`, `set_blueprint_property`, `set_pawn_properties`), Blueprint node-graph wiring (`add_blueprint_event_node`, `add_blueprint_input_action_node`, `add_blueprint_function_node`, `connect_blueprint_nodes`, `add_blueprint_variable`, `find_blueprint_nodes`, `add_blueprint_get_self_component_reference`, `add_blueprint_self_reference`), input mappings (`create_input_mapping`), UMG widget building (`create_umg_widget_blueprint`, `add_text_block_to_widget`, `add_button_to_widget`, `bind_widget_event`, `add_widget_to_viewport`, `set_text_block_binding`), **system** (`execute_python` — run any Python in the editor, the universal escape hatch for anything without a dedicated command — `execute_console_command` via `params.console_command`, `get_class_info`, `list_assets`), **level/world** (`open_level`, `save_current_level`, `save_all`, `new_level`, `get_current_level`), **asset** (`import_asset`, `duplicate_asset`, `rename_asset`, `delete_asset`, `save_asset`, `create_folder`), and **material** (`create_material`, `create_material_instance`, `set_material_parameter`, `assign_material`). Headless build/cook/test is NOT available through this editor socket (it needs UnrealEditor-Cmd); chain Unrealer nodes via Parametrizer for the `run_macro` equivalent.
- **Aimed at**: Building visual game-dev workflows in Tlamatini that talk to a running UE5 editor — automated level setup, Blueprint scaffolding, batch actor spawning, widget UI assembly, material authoring, asset import pipelines, in-editor Python automation, CI-style Blueprint compilation, or "watch a log → take action in the editor → screenshot the result" loops via Raiser. The visual-canvas counterpart of the wrapped `chat_agent_unrealer` Multi-Turn tool.
- **Application example**: A Croner triggers a nightly build at 02:00. A first Unrealer runs `create_blueprint` to scaffold a new Blueprint class. A Parametrizer copies the resulting blueprint name into a second Unrealer that runs `add_component_to_blueprint` with a `StaticMeshComponent`. A third Unrealer runs `compile_blueprint`. A fourth Unrealer runs `spawn_blueprint_actor` at `[0, 0, 100]`. A fifth Unrealer runs `take_screenshot` so the flow leaves visual evidence of the spawned scene. A final Notifier signals completion. (Material example: `create_material` → Parametrizer → `create_material_instance` → Parametrizer → `set_material_parameter` BaseColor=[1,0,0] → `assign_material` onto a level actor.)
- **Pool name pattern**: `unrealer_<n>`
- **Starts other agents**: YES (always, regardless of Unreal command status)
- **Config parameters**:
  - `host`: "127.0.0.1" (Unreal MCP plugin host)
  - `port`: 55557 (Unreal MCP plugin TCP port)
  - `command`: "get_actors_in_level" (one of the 53 supported Unreal MCP commands across nine categories — editor / blueprint / node / project / umg / system / level / asset / material)
  - `params`: {} (command-specific parameters — e.g., `{"name": "MyCube", "type": "StaticMeshActor", "location": [0,0,100]}`)
  - `connect_timeout`: 5 (TCP connect timeout in seconds)
  - `read_timeout`: 10 (response read timeout in seconds)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)

### 59. Reviewer
- **Purpose**: LLM-powered code reviewer. On trigger it resolves a git diff for the configured `repo_path` (a ref like `HEAD~1` / `origin/main`, or — with an empty `diff_ref` — uncommitted working-tree + staged changes), sends the diff to an Ollama model with a rigorous senior-engineer review prompt, parses a **verdict** (`APPROVE` / `REQUEST_CHANGES` / `COMMENT`), and emits an `INI_SECTION_REVIEWER` block. Always triggers `target_agents` so the flow can branch on `verdict`.
- **Used for**: Automated commit / PR review inside a flow; gating a merge or deploy on the review verdict; nightly "review yesterday's commits and email the summary" pipelines.
- **Aimed at**: Treating code review as an unattended, routable flow step. Pair with a Forker that branches on `{verdict}` to auto-merge on APPROVE and notify/stop on REQUEST_CHANGES. The visual-canvas counterpart of the `code-review` skill.
- **Application example**: Starter → Gitter (`pull`) → Reviewer (`diff_ref: origin/main`) → Parametrizer (copies `verdict` into a Forker) → Forker (`APPROVE` → Gitter `merge`; `REQUEST_CHANGES` → Emailer) → Ender.
- **Pool name pattern**: `reviewer_<n>`
- **Starts other agents**: YES (always, regardless of verdict)
- **Config parameters**:
  - `repo_path`: "." (git repository to review)
  - `diff_ref`: "HEAD~1" (ref to diff against; empty string = uncommitted working-tree + staged changes)
  - `focus`: "" (optional reviewer guidance, e.g. "focus on the auth path")
  - `max_diff_chars`: 60000 (diff is truncated past this before being sent to the LLM)
  - `llm`: { host: "http://localhost:11434", model: "@config" }
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the review)

### 60. Analyzer
- **Purpose**: Deterministic static-analysis / security scanner (no LLM — reproducible output). Runs whichever of `bandit`, `semgrep`, `ruff`, `eslint`, `gitleaks`, `pip-audit` are installed on PATH over `target_path`, aggregates findings, and emits an `INI_SECTION_ANALYZER` block whose `status` is `clean` / `findings` / `error` and whose `total_findings` count is a routable header field. Always triggers `target_agents` so the flow can branch on `status` / `total_findings`.
- **Used for**: SAST + secret + dependency auditing as a flow step; blocking a deploy when findings exist; scheduled security sweeps with an emailed report.
- **Aimed at**: Unattended, routable security gating. Pair with a Forker/Counter that branches on `{status}` or `{total_findings}` to stop the flow when issues are found. The visual-canvas counterpart of the `security-audit` skill.
- **Application example**: Croner (02:00) → Gitter (`pull`) → Analyzer (`target_path` = repo) → Parametrizer (copies `status` into a Forker) → Forker (`clean` → Dockerer deploy; `findings` → Emailer alert) → Ender.
- **Pool name pattern**: `analyzer_<n>`
- **Starts other agents**: YES (always, regardless of findings)
- **Config parameters**:
  - `target_path`: "." (file or directory to scan)
  - `tools`: [] (subset of scanners to run; empty = every supported scanner found on PATH)
  - `min_severity`: "low" (headline-count floor: low / medium / high / critical)
  - `max_report_chars`: 60000 (combined scanner output is truncated past this)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the scan)

### 61. Playwrighter
- **Purpose**: Scripted, interactive browser automation via Playwright (Chromium/Firefox/WebKit). Drives a REAL browser through an ordered list of declarative steps (goto / click / fill / press / wait_for / extract_text / extract_attr / screenshot / assert_visible / assert_text / download) and emits an `INI_SECTION_PLAYWRIGHTER` block with `status`, `final_url`, `steps_run`, `assert_result`, plus a `response_body` carrying the extracted values + step trace. Always triggers `target_agents` (success OR failure) so the flow can branch on `status` / `assert_result`.
- **Used for**: INTERACTIVE / AUTHENTICATED / JS-rendered web work that Crawler (static one-shot HTTP fetch) and Googler (web search) cannot do — logging into a site, submitting a multi-step form, clicking through a wizard, scraping a single-page-app dashboard behind a login, running an end-to-end UI check, or capturing a screenshot of a specific post-interaction state.
- **Aimed at**: Treating browser interaction as an unattended, routable flow step. Pair with a Forker that branches on `{assert_result}` (pass/fail) or `{status}` (ok / assert_failed / error); pipe `response_body` through Parametrizer into a File-Creator or Apirer. Set `headless: false` to watch it drive; set `storage_state_out` on one node and `storage_state_in` on a later node to carry a logged-in session across runs. The visual-canvas counterpart of the `chat_agent_playwrighter` Multi-Turn tool.
- **Application example**: Starter → Playwrighter (login + scrape: `start_url` = the login page; `steps` fill credentials → click submit → wait_for `#dashboard` → extract_text `.balance` → assert_visible `#logout`) → Parametrizer (copies `response_body` into an Apirer body) → Apirer (POST the scraped value to a webhook) → Ender. For a visual E2E check: Starter → Playwrighter (drive the UI + `screenshot`) → Image-Interpreter (verify the shot) → Forker → Ender.
- **Pool name pattern**: `playwrighter_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `start_url`: "https://example.com" (first page to open; a leading `goto` is prepended automatically if the first step isn't already one)
  - `browser`: "chromium" (chromium / firefox / webkit)
  - `headless`: true (set false to watch the browser drive)
  - `timeout_ms`: 30000 (default per-step timeout in ms)
  - `nav_wait_until`: "domcontentloaded" (load / domcontentloaded / networkidle / commit)
  - `user_agent`: "" (optional UA override)
  - `viewport_width`: 1920
  - `viewport_height`: 1080
  - `hold_open_seconds`: 0 (keep the browser visible this many seconds AFTER the last step, BEFORE it closes — set it with `headless: false` for "watch the browser, then close" demos; `hold_open_ms` is the finer-grained alias and wins when both are > 0)
  - `storage_state_in`: "" (optional path to a saved session to reuse)
  - `storage_state_out`: "" (optional path to persist the session after this run)
  - `steps`: [] (ordered list of action dicts — the canvas authoring form; see the action verbs above)
  - `output_file`: "playwrighter_results.txt"
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the run)

### 62. Windower
- **Purpose**: The WINDOW MANAGER of the desktop-UI trio (Windower=the window itself, Mouser=clicks inside it, Keyboarder=typing into it). Locates an application window by title and runs ONE window lifecycle operation on it — focus/raise, minimize, maximize, restore, move, resize, move+resize, close, pin always-on-top / clear it, or tile/snap to a screen region — OR enumerates every open window with its geometry and state. Emits an `INI_SECTION_WINDOWER` block (`action`, `window_title`, `matched`, `match_count`, `state`, `left`, `top`, `width`, `height`, plus a `response_body` describing the result / window list). Implemented self-contained with the Win32 API (pywin32). Always triggers `target_agents` (success or soft no-op).
- **Used for**: Managing the window as a whole — NOT clicking controls inside it (that is Mouser) and NOT typing (that is Keyboarder). Use it to bring a freshly launched app to the foreground before typing, to tile two windows side-by-side, to maximize a dashboard before screenshotting, to close a window by title at the end of a flow, or to enumerate which windows are open so a downstream agent can branch on them.
- **Aimed at**: Treating window management as an unattended, routable flow step. Pair it after Executer (launch the app) and a `window_present`-style gate, then before Keyboarder/Mouser (focus the right window first), and at the end of a desktop-UI flow (close the window). A downstream Forker can branch on `{matched}` / `{state}`; a Parametrizer can copy `{width}`/`{height}` into another node. The visual-canvas counterpart of the `chat_agent_windower` Multi-Turn tool.
- **Application example**: In a UI automation flow, a Starter launches Notepad via an Executer, a Windower (`action: focus`, `window_title: Notepad`) brings it reliably to the foreground, a Keyboarder types into it, a Shoter captures the result, and a final Windower (`action: close`, `window_title: Notepad`) cleans up before the Ender. For tiling: a Windower with `action: arrange`, `arrange_mode: left` snaps a log viewer to the left half so a second window can take the right.
- **Pool name pattern**: `windower_<n>`
- **Starts other agents**: YES (always, success or soft no-op)
- **Config parameters**:
  - `action`: "focus" (one of: list, focus, minimize, maximize, restore, move, resize, move_resize, close, topmost, untopmost, arrange)
  - `window_title`: "" (title or substring of the window to act on; optional ONLY for `action: list`, which enumerates every window)
  - `match_mode`: "substring" (substring / exact / regex matching of `window_title`)
  - `match_index`: 0 (0-based; which match to act on when several windows share a title)
  - `pos_x`: 100 (target X — used by move / move_resize)
  - `pos_y`: 100 (target Y — used by move / move_resize)
  - `width`: 1280 (target width — used by resize / move_resize / arrange:center)
  - `height`: 800 (target height — used by resize / move_resize / arrange:center)
  - `arrange_mode`: "left" (used by `action: arrange` — left / right / top / bottom / top-left / top-right / bottom-left / bottom-right / center / full)
  - `activate_after`: true (raise the window to the foreground after a geometry op)
  - `fail_if_absent`: false (when true, hard-fail with a non-zero exit if no window matches, so an upstream gate / Forker can branch on it)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the window operation)

### 63. Kalier
- **Purpose**: Tlamatini's bridge to **Kali Linux** offensive-security tooling via the MCP-Kali-Server (https://www.kali.org/tools/mcp-kali-server/). On trigger it POSTs to the MCP-Kali-Server Flask API (`server.py`, default `http://127.0.0.1:5000`) and runs ONE capability selected by its `action` field, capturing the tool's stdout/stderr into an `INI_SECTION_KALIER` block (`action`, `endpoint`, `subject`, `return_code`, `success`, `timed_out`, `server_url`, plus a `response_body` carrying the raw tool output). Always triggers `target_agents` (success OR failure) so the flow can branch on `{success}` / `{return_code}`.
- **Used for**: AI-assisted PENETRATION TESTING, RECON and CTF solving as an unattended flow step — port/service scanning (`nmap`), web content / directory busting (`gobuster`, `dirb`), web-server scanning (`nikto`), SQL-injection testing (`sqlmap`), WordPress scanning (`wpscan`), SMB/Samba enumeration (`enum4linux`), credential brute-forcing (`hydra`), hash cracking (`john`), exploitation (`metasploit`), arbitrary shell commands on the Kali box (`command`), or an API-server health probe (`health`).
- **Aimed at**: Building visual, repeatable offensive-security pipelines. Chain a recon `nmap` Kalier → Parametrizer (copy `{subject}`/open ports into the next node) → an enumeration Kalier → a Forker that branches on `{success}` → an exploitation Kalier → File-Creator (write the loot) → Ender. Point `server_url` at the running API server (tunnel a remote Kali box with `ssh -L 5000:localhost:5000 user@KALI_IP`). **Authorized targets only.** The visual-canvas counterpart of the `chat_agent_kalier` Multi-Turn tool.
- **Application example**: Starter → Kalier (`action: nmap`, `target: 10.0.0.5`, `scan_type: -sCV`) → Parametrizer (pipe `response_body` into a Summarizer or a follow-up Kalier) → Kalier (`action: gobuster`, `url: http://10.0.0.5`) → Forker (branch on `{success}`) → Ender. For credential work: Starter → Kalier (`action: hydra`, `target: 10.0.0.5`, `service: ssh`, `username: root`, `password_file: /usr/share/wordlists/rockyou.txt`) → Notifier → Ender.
- **Pool name pattern**: `kalier_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `action`: "nmap" (one of: command, nmap, gobuster, dirb, nikto, sqlmap, metasploit, hydra, john, wpscan, enum4linux, health)
  - `server_url`: "http://127.0.0.1:5000" (base URL of the MCP-Kali-Server Flask API)
  - `timeout`: 300 (seconds to wait for the API HTTP response)
  - `target`: "" (IP/hostname — used by nmap, nikto, hydra, enum4linux)
  - `url`: "" (target URL — used by gobuster, dirb, sqlmap, wpscan)
  - `additional_args`: "" (extra raw CLI flags appended to the tool invocation)
  - `command`: "" (the shell command — used by action=command)
  - `scan_type`: "-sCV" (nmap scan flags)
  - `ports`: "" (nmap port list/range, e.g. "22,80,443" or "1-1000")
  - `mode`: "dir" (gobuster mode: dir / dns / fuzz / vhost)
  - `wordlist`: "/usr/share/wordlists/dirb/common.txt" (gobuster / dirb / john)
  - `data`: "" (sqlmap POST data string)
  - `module`: "" (metasploit module path)
  - `options`: {} (metasploit module options as a mapping)
  - `service`: "" (hydra service: ssh / ftp / http-post-form / ...)
  - `username`: "" / `username_file`: "" (hydra — single username OR a list)
  - `password`: "" / `password_file`: "" (hydra — single password OR a list)
  - `hash_file`: "" (john — file containing hashes to crack)
  - `format`: "" (john — optional hash format hint, e.g. raw-md5)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the run)

### 64. STM32er
- **Purpose**: Tlamatini's bridge to the **STM32 Template Project MCP server** (https://github.com/XAIHT/STM32TemplateProjectMCP). On trigger it spawns that FastMCP **stdio** server (`mcp/stm32_mcp_server.py`), performs the MCP initialize handshake, calls ONE capability selected by its `action` field via JSON-RPC `tools/call`, captures the result into an `INI_SECTION_STM32ER` block (`action`, `tool`, `ok`, `returncode`, `success`, `project_dir`, `session_id`, `stage`, plus a `response_body` carrying the tool stdout/stderr or JSON), then shuts the server down. Always triggers `target_agents` (success OR failure) so the flow can branch on `{success}` / `{returncode}`.
- **Used for**: Scaffolding, authoring, building, flashing and OBSERVING STM32 firmware across the **WHOLE ST 32-bit line (Blue Pill → F7 / G / L / H7 / U5 / WB)** as unattended flow steps — **no IDE GUI**. STM32er has **two backends** (`stm32_backend`, default `auto`): the **PlatformIO backend** — set a `board` (e.g. `bluepill_f103c8`, `nucleo_h743zi`); actions `list_boards` / `create_project` / `write_source` / `build` / `flash`(=upload) / `build_and_flash` / `monitor` / the one-call `scaffold_build_flash` / `pkg_*` / `check` / `test`; zero-config auto-installs PlatformIO Core (SHARED with ESP32er); `framework` defaults to `arduino`. And the **template-MCP backend** (STM32F407VG + serial/SWD HIL), whose `action` field selects ONE of the 23 MCP tools: environment (`get_config`, `discover_toolchain_tool`); project lifecycle (`create_project`, `write_source`, `read_source`, `list_sources`, `clean`); build & flash (`build`, `list_artifacts`, `flash`, `build_and_flash`, `erase`, `reset`); serial VCP HIL (`serial_list_ports`, `serial_connect`, `serial_send`, `serial_read`, `serial_disconnect`); live SWD memory HIL (`read_memory`, `write_memory`, `live_memory_start`, `live_memory_read`, `live_memory_stop`). PLUS two composite actions that chain the stateful tools within one server run: `serial_session` (connect → send|read → disconnect) and `live_monitor` (start → stream `monitor_seconds` → read → stop). PLUS two meta-actions handled by STM32er itself: `bootstrap` (download + install + validate the MCP) and `validate` (full environment preflight report — no build/flash).
- **Aimed at**: Building visual, repeatable firmware pipelines — e.g. an autonomous agent that regenerates and re-flashes a robot's firmware. Chain `create_project` → Parametrizer (carry `{project_dir}` forward) → `write_source` → `build` → `flash` → a `live_monitor` / `serial_session` that proves it runs on real silicon, with a Forker branching on `{success}`. **Zero-config**: leave `server_script` blank and STM32er DOWNLOADS + installs the MCP itself on first use (shallow `git clone`, or a GitHub-zip fallback when git is absent; pip-installs `mcp`/`pyserial`; validates) into a per-user cache — `action='bootstrap'` does this explicitly, so the user installs only STM32CubeIDE. Before every compile/flash STM32er runs a **safety preflight** (validates the arm-none-eabi-gcc toolchain / STM32CubeIDE / build tool / programmer / ST-LINK driver + connected probe / target device family) and REFUSES rather than mis-build or mis-flash: compile-only actions need NO board, but flash/erase/reset/serial/SWD/live_* require a connected ST-LINK, and on the template-MCP backend a cross-family `device` is refused **and ROUTED to the PlatformIO backend** (which spans the mainstream line and refuses only the newest silicon — STM32C0/H5/U0/WBA/N6 — awaiting the ST-native CubeCLT backend, Phase 2/3); `action='validate'` reports the whole environment without building. Set `mcp_python` only if the server's Python lacks `mcp`/`pyserial`. For the PlatformIO backend the canonical Blue-Pill blink is a SINGLE node: STM32er (`stm32_backend: platformio`, `board: bluepill_f103c8`, `action: scaffold_build_flash`, `content: <Arduino blink>`). The visual-canvas counterpart of the `chat_agent_stm32er` Multi-Turn tool.
- **Application example**: Starter → STM32er (`action: create_project`, `name: leg_ctrl`, `dest_parent: C:/robot/fw`) → Parametrizer (map `{project_dir}` into the next node) → STM32er (`action: write_source`, `rel_path: Core/Src/main.c`, `content: <generated firmware>`) → Parametrizer → STM32er (`action: build_and_flash`) → Forker (branch on `{success}`) → STM32er (`action: live_monitor`, `variables: ["g_blink_count","g_led_index"]`, `monitor_seconds: 5`) → File-Creator (write the samples) → Ender.
- **Pool name pattern**: `stm32er_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `action`: "get_config" (one of the 23 MCP tools listed above, or `serial_session` / `live_monitor`, or the `bootstrap` / `validate` meta-actions)
  - `server_script`: "" (path to the MCP stdio server; **blank = zero-config auto-download** into a per-user cache; set ONLY to point at an existing local checkout)
  - `auto_bootstrap`: true / `mcp_repo_url`: "https://github.com/XAIHT/STM32TemplateProjectMCP.git" / `mcp_ref`: "" / `mcp_install_dir`: "" / `auto_update`: false / `pip_install`: true (zero-config bootstrap — download/update the MCP + install its `mcp`/`pyserial` deps)
  - `preflight`: true / `device`: "" (safety preflight — validate compiler/CubeIDE/programmer/ST-LINK/device family and REFUSE hardware actions with no board or a cross-family `device`; "" = the template's part)
  - `mcp_python`: "" (Python that has the `mcp`/`pyserial` packages; "" = reuse the agent's Python)
  - `template_dir`: "" (STM32_TEMPLATE_DIR env; "" = server default = parent of server_script)
  - `ide_root`: "" (STM32_IDE_ROOT env for toolchain discovery; "" = server auto-discovers)
  - `startup_timeout`: 30 / `call_timeout`: 600 (handshake + per-tool timeouts in seconds)
  - `project_dir`: "" (project root from create_project — used by most build/flash/source tools)
  - `name`: "" / `dest_parent`: "" / `overwrite`: false (create_project)
  - `rel_path`: "" / `content`: "" (write_source / read_source)
  - `system`: "make" ("make" | "cmake") / `jobs`: 8 / `clean_first`: false (build) / `binary`: "bin" (flash: bin|elf|hex)
  - `discover_ide_root`: "" (discover_toolchain_tool)
  - `port`: "" / `baud`: 0 / `data`: "" / `read_response`: true / `read_timeout`: 2.0 / `line_ending`: "" / `serial_timeout`: 2.0 / `max_bytes`: 4096 (serial_* / serial_session)
  - `address`: "" / `symbol`: "" / `elf`: "" / `count`: 1 / `width`: 32 / `value`: "" (read_memory / write_memory)
  - `variables`: "" (JSON array) / `interval_ms`: 500 / `output_path`: "" / `session_id`: "" / `last_n`: 10 / `monitor_seconds`: 5 (live_memory_* / live_monitor)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the run)

### 65. ESP32er
- **Purpose**: Tlamatini's bridge to **PlatformIO Core** (https://platformio.org). On trigger it resolves the `pio` CLI (auto-installing PlatformIO Core when absent), runs ONE capability selected by its `action` field as a direct `pio` subprocess, captures the result into an `INI_SECTION_ESP32ER` block (`action`, `tool`, `ok`, `returncode`, `success`, `project_dir`, `port`, `environment`, `stage`, plus a `response_body` carrying the `pio` stdout/stderr). Always triggers `target_agents` (success OR failure) so the flow can branch on `{success}` / `{returncode}`.
- **Used for**: Scaffolding, authoring, building, uploading (flashing) and OBSERVING ESP32 / ESP8266 / Espressif firmware as unattended flow steps — **no IDE**. Unlike STM32er (which drives an MCP server), PlatformIO ships a complete CLI, so ESP32er calls `pio` directly. The `action` field selects ONE capability: environment/meta (`bootstrap`, `validate`, `system_info`, `boards`); project lifecycle (`create_project`, `write_source`, `read_source`, `list_sources`, `clean`); build & flash (`build`, `upload`, `build_and_upload`, `list_artifacts`); serial HIL (`device_list`, `monitor` — a bounded `pio device monitor` drained for `monitor_seconds`, and the composite `monitor_session` = upload → monitor in one run); packages & QA (`pkg_install`, `pkg_list`, `pkg_update`, `check`, `test`).
- **Aimed at**: Building visual, repeatable ESP32 firmware pipelines. Chain `create_project` (`board: esp32dev`) → Parametrizer (carry `{project_dir}` forward) → `write_source` (drop generated `src/main.cpp`) → `build` → `upload` → a `monitor` / `monitor_session` that proves it runs on real silicon, with a Forker branching on `{success}`. **Zero-config**: leave `pio_executable` blank and ESP32er DOWNLOADS + installs PlatformIO Core itself on first use (the official `get-platformio.py` installer, with a `pip install platformio` fallback) into a per-user cache — `action='bootstrap'` does this explicitly, so the user installs only the board USB driver. Before every build/upload ESP32er runs a **safety preflight** (validates `pio` resolvable + a `platformio.ini`, and for upload/monitor that a serial port is connected) and REFUSES rather than run a build/upload that cannot succeed; `action='validate'` reports the whole environment without building. NOTE: the FIRST build downloads the espressif32 platform + toolchain (hundreds of MB) so it is slow. The visual-canvas counterpart of the `chat_agent_esp32er` Multi-Turn tool.
- **Application example**: Starter → ESP32er (`action: create_project`, `project_dir: C:/esp/blink`, `board: esp32dev`) → Parametrizer (map `{project_dir}` into the next node) → ESP32er (`action: write_source`, `rel_path: src/main.cpp`, `content: <generated firmware>`) → Parametrizer → ESP32er (`action: upload`) → Forker (branch on `{success}`) → ESP32er (`action: monitor`, `monitor_seconds: 8`) → File-Creator (write the serial output) → Ender.
- **Pool name pattern**: `esp32er_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `action`: "validate" (one of the capabilities listed above)
  - `pio_executable`: "" (path to an existing `pio`/`platformio` binary; **blank = zero-config auto-install** into a per-user cache; set ONLY to point at a pre-installed PlatformIO)
  - `auto_bootstrap`: true / `pio_install_method`: "script" ("script" | "pip") / `pio_core_dir`: "" / `auto_update`: false / `pip_install`: true (zero-config bootstrap — install/refresh PlatformIO Core)
  - `preflight`: true (safety preflight — validate `pio`/`platformio.ini`/serial port and REFUSE a build/upload that cannot succeed)
  - `project_dir`: "" (PlatformIO project root, holds `platformio.ini` — used by build/upload/monitor/clean/...)
  - `board`: "esp32dev" / `framework`: "" ("arduino" | "espidf"; "" = the board's default) (create_project / preflight)
  - `environment`: "" (platformio.ini [env:NAME] to target; "" = default/all) / `command_timeout`: 900 (seconds for a single `pio` run)
  - `rel_path`: "" / `content`: "" (write_source / read_source)
  - `port`: "" / `baud`: 115200 / `monitor_seconds`: 10 (upload / monitor / monitor_session; "" port = PlatformIO auto-detect)
  - `boards_query`: "" (boards search) / `pkg_spec`: "" (pkg_install library spec)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the run)

### 66. Arduiner
- **Purpose**: Tlamatini's bridge to the **Arduino CLI** (https://arduino.github.io/arduino-cli/). On trigger it resolves the `arduino-cli` binary (auto-downloading it when absent), runs ONE capability selected by its `action` field as a direct `arduino-cli` subprocess, captures the result into an `INI_SECTION_ARDUINER` block (`action`, `tool`, `ok`, `returncode`, `success`, `fqbn`, `port`, `sketch_path`, `stage`, plus a `response_body` carrying the `arduino-cli` stdout/stderr). Always triggers `target_agents` (success OR failure) so the flow can branch on `{success}` / `{returncode}`.
- **Used for**: Scaffolding, authoring, building, uploading (flashing) and OBSERVING classic-Arduino / AVR / SAMD / Arduino-core firmware as unattended flow steps — **no IDE**. Like ESP32er (and unlike STM32er's MCP server), arduino-cli ships a complete CLI, so Arduiner calls it directly. **The microcontroller is selected by `fqbn`** (e.g. `arduino:avr:uno`, `arduino:avr:mega2560`, `arduino:samd:mkr1000`, `esp32:esp32:esp32`). The `action` field selects ONE capability: environment/meta (`bootstrap`, `validate`, `system_info`, `boards`, `device_list`); cores & libraries (`core_update_index`, `core_search`, `core_list`, `core_install`, `core_uninstall`, `lib_update_index`, `lib_search`, `lib_list`, `lib_install`); project lifecycle (`create_project`, `write_source`, `read_source`, `list_sources`); build & flash (`build`, `upload`, `build_and_upload`, `clean`, `list_artifacts`); serial HIL (`monitor` — a bounded `arduino-cli monitor --config baudrate=<baud>` drained for `monitor_seconds`, and the composite `monitor_session` = upload → monitor in one run).
- **Aimed at**: Building visual, repeatable Arduino firmware pipelines. Chain `create_project` (`fqbn: arduino:avr:uno`) → Parametrizer (carry `{sketch_path}` forward) → `write_source` (drop generated `.ino`) → `build` → `upload` → a `monitor` / `monitor_session` that proves it runs on real silicon, with a Forker branching on `{success}`. **Zero-config**: leave `arduino_cli_executable` blank and Arduiner DOWNLOADS + installs the arduino-cli binary itself on first use (the platform release archive from downloads.arduino.cc) into a per-user cache, runs `core update-index`, and AUTO-INSTALLS the board's core for the FQBN before a build (`auto_core_install`) — `action='bootstrap'` does the install explicitly, so the user installs only the board USB driver. For THIRD-PARTY silicon (ESP32/STM32/RP2040) set `additional_urls` to the vendor's `package_*_index.json`. Before every build/upload Arduiner runs a **safety preflight** (validates `arduino-cli` resolvable + a sketch `.ino` + an FQBN, and for upload/monitor that a serial port is connected) and REFUSES rather than run a build/upload that cannot succeed; `action='validate'` reports the whole environment without building. `create_project` scaffolds from the bundled **ArduinoTemplateProject** (the Arduino analog of STM32er's STM32 Template Project / ESP32er's `pio` scaffold). The visual-canvas counterpart of the `chat_agent_arduiner` Multi-Turn tool.
- **Application example**: Starter → Arduiner (`action: create_project`, `sketch_path: C:/arduino/blink`, `fqbn: arduino:avr:uno`) → Parametrizer (map `{sketch_path}` into the next node) → Arduiner (`action: write_source`, `rel_path: blink.ino`, `content: <generated firmware>`) → Parametrizer → Arduiner (`action: upload`, `port: COM3`) → Forker (branch on `{success}`) → Arduiner (`action: monitor`, `monitor_seconds: 8`) → File-Creator (write the serial output) → Ender.
- **Pool name pattern**: `arduiner_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `action`: "validate" (one of the capabilities listed above)
  - `arduino_cli_executable`: "" (path to an existing `arduino-cli` binary; **blank = zero-config auto-install** into a per-user cache; set ONLY to point at a pre-installed CLI)
  - `auto_bootstrap`: true / `arduino_cli_install_dir`: "" / `auto_update`: false (zero-config bootstrap — download/refresh the arduino-cli binary)
  - `preflight`: true (safety preflight — validate cli/sketch/fqbn/serial port and REFUSE a build/upload that cannot succeed)
  - `fqbn`: "arduino:avr:uno" (THE microcontroller selector — VENDOR:ARCH:BOARD[:opts]; use `device_list`/`boards` to discover it)
  - `sketch_path`: "" (the sketch folder holding `<folder>.ino` — set by create_project; used by build/upload/monitor/clean/...)
  - `auto_core_install`: true (install the FQBN's platform/core before a build when missing) / `additional_urls`: "" (package_*_index.json for third-party cores)
  - `rel_path`: "" / `content`: "" (write_source / read_source)
  - `core_spec`: "" (core_install/uninstall/search target, e.g. `arduino:avr`) / `lib_spec`: "" (lib_install/search target) / `boards_query`: "" (search filter)
  - `warnings`: "none" / `build_property`: "" / `extra_compile_args`: "" / `command_timeout`: 900 (build knobs)
  - `port`: "" / `programmer`: "" / `baud`: 115200 / `monitor_seconds`: 10 (upload / monitor; "" port = arduino-cli auto-detect)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the run)

### 67. Camcorder
- **Purpose**: Captures from a SYSTEM CAMERA (webcam) using OpenCV. On trigger it opens the configured camera and either takes ONE photo (the default) or records a video segment of `video_duration_seconds`, saves the file with a timestamped collision-proof name, emits an `INI_SECTION_CAMCORDER` block (`output_path`, `output_dir`, `filename`, `media_type`, `camera_index`, `duration_seconds`, `resolution`, `fps`, plus a `response_body`), and always triggers `target_agents`. It is read-only/observational (like Shoter) — it appears in the Exec Report.
- **Used for**: Grabbing a webcam still or recording a short clip as an unattended flow step — visual proof-of-presence, time-lapse stills, "what does the camera see", or a recorded segment for a downstream Image-Interpreter / File-Creator. Distinct from **Shoter**, which captures the SCREEN; Camcorder captures the physical CAMERA. Files default to the user's Pictures folder under `TlamatiniCamcorder`.
- **Aimed at**: Visual capture pipelines from real cameras. Pair `capture_mode: photo` → Parametrizer (carry `{output_path}`) → Image-Interpreter to analyze the shot, or schedule with a Croner for periodic snapshots. The default mode is a single photo; switch `capture_mode` to `video` with a `video_duration_seconds` to record. **Resolution is optional**: leave `resolution_width`/`resolution_height` at 0 to use the camera's native resolution (recommended — a webcam only supports a discrete set of modes), or request a specific one (the applied value is read back into the log + INI block). Pick a non-default camera on multi-camera machines with `camera_index`.
- **Application example**: Starter → Camcorder (`capture_mode: photo`, `camera_index: 0`) → Parametrizer (map `{output_path}` into the next node's `image_path`) → Image-Interpreter ("Describe who/what is in front of the camera") → Forker (branch on the description) → Ender. Or a recording flow: Starter → Camcorder (`capture_mode: video`, `video_duration_seconds: 15`) → File-Creator (log the saved clip path) → Ender.
- **Pool name pattern**: `camcorder_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `camera_index`: 0 (OpenCV device index; 0 = default camera, set 1/2/... for others)
  - `capture_mode`: "photo" ("photo" = one shot, the default | "video" = record a segment)
  - `video_duration_seconds`: 10 (record length when capture_mode == video)
  - `video_fps`: 20.0 (target FPS for video; the camera's reported FPS is preferred when sane)
  - `resolution_width`: 0 / `resolution_height`: 0 (0 x 0 = camera native resolution; W x H requests a specific one)
  - `warmup_seconds`: 1.0 (let the camera auto-expose before capture)
  - `output_dir`: "" ("" = <User Pictures>/TlamatiniCamcorder)
  - `target_agents`: [] (downstream agents to start after the capture)

### 68. Recorder
- **Purpose**: Records AUDIO from a system input device (MICROPHONE) using `sounddevice` and saves a WAV (written with the stdlib `wave` module). On trigger it resolves the input device, records `record_seconds` of audio, saves the file with a timestamped collision-proof name, emits an `INI_SECTION_RECORDER` block (`output_path`, `output_dir`, `filename`, `device_index`, `device_name`, `sample_rate`, `channels`, `duration_seconds`, `format`, plus a `response_body`), and always triggers `target_agents`. The audio sibling of Camcorder (camera) and Shoter (screen); read-only/observational, so it appears in the Exec Report.
- **Used for**: Capturing sound as an unattended flow step — a voice memo, an ambient-noise sample, a microphone test, or an audio clip for a downstream File-Creator / transcription step. Distinct from Camcorder (camera) and Shoter (screen); Recorder captures the MICROPHONE. Files default to the user's Music folder under `TlamatiniRecords`.
- **Aimed at**: Audio-capture pipelines from a real microphone. By default it records from the SYSTEM DEFAULT input device — pick another mic on a multi-microphone machine with `device_index` (the agent logs the numbered device list at startup) or by name with `device_name`. **Sampling rate is optional**: leave `sample_rate` at 0 to use the device's native default rate (recommended — the device always supports it), or force one (`44100`/`48000`/`16000`). `channels` defaults to mono (1) and is clamped to the device's max. Pair with a Croner for periodic recordings, or Parametrizer to carry `{output_path}` to a downstream node.
- **Application example**: Starter → Recorder (`record_seconds: 10`, `device_index: -1`) → Parametrizer (map `{output_path}` into the next node's `file_path`) → File-Creator (log the saved clip path) → Ender. Or a scheduled capture: Croner → Recorder (`sample_rate: 16000`) → Sleeper → Croner (loop).
- **Pool name pattern**: `recorder_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `device_index`: -1 (-1 = system default mic; 0/1/2/... = a specific PortAudio input-device index)
  - `device_name`: "" (optional case-insensitive substring to pick the mic by name; only used when device_index is -1)
  - `record_seconds`: 5 (how many seconds of audio to record)
  - `sample_rate`: 0 (0 = device native default rate, recommended; or 44100/48000/16000)
  - `channels`: 1 (1 = mono, the default; 2 = stereo; clamped to the device max)
  - `input_gain_percent`: 100 (software/digital gain %, 100 = unity/default; 200 = louder, 50 = quieter, 0 = silence; post-capture so amplifying may clip — the clipped-sample count is reported)
  - `output_dir`: "" ("" = <User Music>/TlamatiniRecords)
  - `target_agents`: [] (downstream agents to start after the recording)

### 69. AudioPlayer
- **Purpose**: PLAYS an audio file through a system audio OUTPUT device (speakers / audio out) using `soundfile` + `sounddevice`. On trigger it reads `audio_file`, resolves the output device, applies a software volume, plays for `time_played` seconds (whole file once when 0, truncating a longer file, looping a shorter one with a streaming callback), emits an `INI_SECTION_AUDIOPLAYER` block (`input_path`, `input_dir`, `filename`, `device_index`, `device_name`, `file_sample_rate`, `play_sample_rate`, `channels`, `volume_percent`, `clipped_samples`, `file_duration_seconds`, `time_played_requested`, `played_seconds`, `play_mode`, `loops`, `partial_segment`, `format`, `status`, plus a `response_body`), and ALWAYS triggers `target_agents` (success or failure). The playback counterpart of Recorder (microphone-IN) — AudioPlayer is speakers-OUT; observational/output, so it appears in the Exec Report.
- **Used for**: Playing a sound as an unattended flow step — an audible alert/chime on an event, a voice prompt, playing back a clip a Recorder just captured, or a fixed-length audio cue. Distinct from Recorder (records the mic) and Notifier (in-browser popup); AudioPlayer drives the SPEAKERS.
- **Aimed at**: Audio-playback steps. By default it plays to the SYSTEM DEFAULT output device — pick another with `device_index` (the agent logs the numbered output-device list at startup) or by name with `device_name`. `volume_percent` is a software gain (100 = unity; NOT the OS volume slider). `time_played` shapes the length: 0 = whole file once, N>0 = exactly N seconds (truncate a longer file / loop a shorter one). **Sampling rate is optional**: leave `sample_rate` at 0 to play at the file's own native rate (recommended, correct pitch), or force one (alters pitch — the audio is not resampled). Pair with Parametrizer to carry a `{output_path}` from a Recorder/Camcorder into AudioPlayer's `audio_file`, or with a Forker to branch on `{status}`.
- **Application example**: Starter → Recorder (`record_seconds: 5`) → Parametrizer (map Recorder's `{output_path}` into AudioPlayer's `audio_file`) → AudioPlayer (`time_played: 0`) → Ender (record a clip then play it straight back). Or an audible alert: Starter → Monitor-Log → Raiser (on `FATAL`) → AudioPlayer (`audio_file: alert.wav`, `time_played: 10`) → Ender.
- **Pool name pattern**: `audioplayer_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `audio_file`: "" (REQUIRED — path to the audio file to play; WAV/FLAC/OGG/AIFF, MP3 with a recent libsndfile)
  - `device_index`: -1 (-1 = system default output/speakers; 0/1/2/... = a specific PortAudio output-device index)
  - `device_name`: "" (optional case-insensitive substring to pick the output device by name; only used when device_index is -1)
  - `volume_percent`: 100 (software/digital gain %, 100 = unity/default; 200 = louder, 50 = quieter, 0 = silence; amplifying may clip — the clipped-sample count is reported)
  - `time_played`: 0 (seconds to play; 0 = whole file once; N>0 = exactly N seconds, truncating a longer file or looping a shorter one)
  - `sample_rate`: 0 (0 = file's native rate, recommended; a non-zero value forces the output rate and alters pitch — not resampled)
  - `target_agents`: [] (downstream agents to start after playback)

### 70. VideoPlayer
- **Purpose**: PLAYS a video file (WITH audio) on a chosen DISPLAY (screen) using `ffpyplayer` (decode + synchronized audio + volume; its pip wheel bundles ffmpeg+SDL so nothing external is needed) and OpenCV for the window. On trigger it reads `video_file`, resolves the target monitor, opens a sized/fullscreen window on it, sets the volume, plays for `time_played` seconds (whole video once when 0, truncating a longer file, looping a shorter one), emits an `INI_SECTION_VIDEOPLAYER` block (`input_path`, `input_dir`, `filename`, `display_index`, `display_geometry`, `video_width`, `video_height`, `window_width`, `window_height`, `fullscreen`, `volume_percent`, `backend`, `has_audio`, `file_duration_seconds`, `time_played_requested`, `played_seconds`, `play_mode`, `loops`, `partial_segment`, `format`, `status`, plus a `response_body`), and ALWAYS triggers `target_agents`. The on-screen sibling of AudioPlayer (speakers); observational/output, so it appears in the Exec Report. If ffpyplayer is unavailable it plays SILENTLY via OpenCV (volume no-op).
- **Used for**: Showing a video as an unattended flow step — a demo/intro clip on a kiosk screen, an alert video on an event, playing back a captured clip, or a fixed-length looping signage segment. Distinct from AudioPlayer (sound only) and Shoter (still screenshot); VideoPlayer drives a SCREEN window with motion + sound.
- **Aimed at**: Video-playback steps. By default it plays on the PRIMARY display — pick another with `display_index` (the agent logs the numbered display list at startup). `volume_percent` is the audio level (100 = full). `time_played` shapes the length: 0 = whole video once, N>0 = exactly N seconds (truncate a longer file / loop a shorter one). `window_width`/`window_height` size the window (0 = native); `fullscreen: true` fills the display; `keep_aspect: true` letterboxes. Pair with Parametrizer to carry a `{output_path}` from a Camcorder/another source into VideoPlayer's `video_file`, or a Forker to branch on `{status}`.
- **Application example**: Starter → VideoPlayer (`video_file: intro.mp4`, `fullscreen: true`, `display_index: 1`) → Ender (play a fullscreen intro on the second monitor). Or a looping signage clip: Croner → VideoPlayer (`time_played: 300`, `window_width: 1280`, `window_height: 720`) → Sleeper → Croner (loop).
- **Pool name pattern**: `videoplayer_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `video_file`: "" (REQUIRED — path to the video file to play; .mp4/.mov/.mkv/.avi/.webm, any ffmpeg container)
  - `display_index`: -1 (-1 = primary monitor; 0/1/2/... = a specific monitor index)
  - `volume_percent`: 100 (audio volume %, 100 = full/default; 50 = half, 0 = muted; over 100 capped at 100)
  - `time_played`: 0 (seconds to play; 0 = whole video once; N>0 = exactly N seconds, truncating a longer file or looping a shorter one)
  - `window_width`: 0 (window width in px; 0 = video's native width; ignored when fullscreen)
  - `window_height`: 0 (window height in px; 0 = video's native height; ignored when fullscreen)
  - `fullscreen`: false (true = fill the chosen display, ignoring the window size)
  - `keep_aspect`: true (true = letterbox/pillarbox so the picture is never distorted; false = stretch to fill)
  - `target_agents`: [] (downstream agents to start after playback)

### 71. Talker
- **Purpose**: TEXT-TO-SPEECH (TTS): SPEAKS `input_text` aloud through a system audio OUTPUT device (speakers) by driving an OLLAMA connection that runs a neural TTS model (initial global default `legraphista/Orpheus:latest`; `model: "@config"` follows Config → Models → Speech). On trigger it builds an Orpheus prompt (`<voice>: <text>`, with an optional emotive tag and language hint), streams the model's audio TOKENS over the Ollama HTTP API, decodes them to a 24 kHz waveform with the SNAC neural codec, saves a WAV, plays it, emits an `INI_SECTION_TALKER` block (`output_path`, `output_dir`, `filename`, `model`, `language`, `voice`, `gender`, `emotion`, `sample_rate`, `audio_seconds`, `char_count`, `played`, `status`, plus a `response_body`), and ALWAYS triggers `target_agents`. The voice-synthesis sibling of the media family — AudioPlayer plays an existing FILE, Talker GENERATES speech from text; observational/output, so it appears in the Exec Report. NOTE: hearing audio needs `snac` + `torch` installed; without them Talker saves the audio tokens and reports `status: tokens_only`.
- **Used for**: Speaking a generated/known string as an unattended flow step — an audible spoken alert, a voice prompt or announcement, reading back an LLM-generated message (from Prompter/Summarizer via Parametrizer), or pronouncing a word/phrase. Distinct from AudioPlayer (plays an existing file) and Notifier (in-browser popup); Talker SYNTHESISES speech.
- **Aimed at**: TTS steps. **FEMALE VOICE ONLY (Tlamatini is female — a male voice is FORBIDDEN BY DESIGN).** `voice` selects one of the permitted FEMALE Orpheus voices: tara [default], leah, jess, mia, zoe (the only accepted `gender` is `female`). NEVER set `voice` to a male voice (leo/dan/zac) or `gender: male` — the agent refuses such a request by closing its execution entirely ("male voice is forbidden by design — NOW CLOSING.. BYE"), so the flow step produces no audio. `language` passes a hint to the model (base model is English-only; a multilingual fine-tune speaks others). `emotion` weaves a paralinguistic tag (laugh/chuckle/sigh/cough/sniffle/groan/yawn/gasp) into the speech. `model`/`ollama_url`/`ollama_token` configure the Ollama connection; generation knobs are `temperature`/`top_p`/`top_k`/`min_p`/`repetition_penalty`/`max_tokens`/`seed`. Playback uses `device_index`/`device_name`/`volume_percent`/`sample_rate`; the WAV is always saved to `output_dir`. Pair with Parametrizer to carry a `{response_body}` from a Prompter/Summarizer into Talker's `input_text`, or a Forker to branch on `{status}`.
- **Application example**: Starter → Prompter (ask the LLM for a one-line greeting) → Parametrizer (map Prompter's `{response_body}` into Talker's `input_text`) → Talker (`voice: leah`, `emotion: chuckle`) → Ender (have the LLM write a line and speak it aloud). Or a spoken alert: Starter → Monitor-Log → Raiser (on `FATAL`) → Talker (`input_text: "A fatal error was detected"`, `voice: tara`) → Ender. (Always a female voice — leah/tara above.)
- **Pool name pattern**: `talker_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `input_text`: "" (REQUIRED — the text to pronounce / speak aloud)
  - `ollama_url`: "http://localhost:11434" (Ollama server hosting the TTS model)
  - `ollama_token`: "" (optional bearer token for an authenticated Ollama gateway)
  - `model`: "@config" (inherits `talker_model`) (the Ollama TTS model; e.g. legraphista/Orpheus:latest)
  - `language`: "en" (language hint; base model is English-only, multilingual fine-tunes accept others)
  - `voice`: "@config" (inherits `talker_voice`) (FEMALE voices ONLY: tara/leah/jess/mia/zoe — a male voice is FORBIDDEN BY DESIGN and aborts the agent)
  - `gender`: "" (optional; only `female` accepted, only used when `voice` is empty/"auto"; a non-female value aborts the agent)
  - `emotion`: "" (optional emotive tag: laugh/chuckle/sigh/cough/sniffle/groan/yawn/gasp)
  - `include_language_in_prompt`: true (weave a non-English language tag into the prompt)
  - `temperature`: 0.6, `top_p`: 0.9, `top_k`: 40, `min_p`: 0.0, `repetition_penalty`: 1.1 (keep >= 1.1), `max_tokens`: 4096, `seed`: -1 (-1 = random)
  - `request_timeout`: 300 (seconds to wait for the Ollama response)
  - `play_audio`: true (play on the speakers after decoding; false = save only)
  - `device_index`: -1 (-1 = system default output; 0/1/2/... = a specific output device)
  - `device_name`: "" (optional case-insensitive substring to pick the output device by name)
  - `volume_percent`: 100 (software gain %, 100 = unity)
  - `sample_rate`: 0 (0 = the model's native 24 kHz, recommended)
  - `output_dir`: "" ("" = the user's Music folder under TlamatiniTalker)
  - `target_agents`: [] (downstream agents to start after speaking)

### 72. Whisperer
- **Purpose**: SPEECH-TO-TEXT (STT / voice recognition): turns SPOKEN AUDIO into a STRING of text. 100% self-sufficient for the microphone — it OPENS, CONFIGURES (channels, sample rate, gain) and RECORDS the mic ITSELF (does NOT depend on Recorder), or transcribes a given audio FILE. **⚠️ SINCE 2026-09-11 THE DEFAULT IS A SOUND GATE, NOT A FIXED BLOCK**: with `record_seconds: 0` (the default) it keeps recording while the speaker is still talking and STOPS ON ITS OWN after `silence_timeout_seconds` (default 3.5) of continuous silence, up to the `max_record_seconds` ceiling (default 300). Give `record_seconds` a number and it records exactly that long with the gate OFF — the same idiom as `sample_rate: 0` meaning the native rate. Runs faster-whisper LOCALLY by default (auto-detects an NVIDIA GPU and ALWAYS falls back to CPU), or a cloud Whisper API (Groq/OpenAI); optionally tidies the transcript with an Ollama LLM (Ollama CANNOT transcribe — post-processing only). Emits an `INI_SECTION_WHISPERER` block (`transcript_path`, `audio_path`, `input_source`, `engine`, `model`, `device`, `language`, `duration_seconds` — the length ACTUALLY captured, not the length requested —, `segments`, `word_count`, `status`, plus the appended gate fields `capture_mode` / `stop_reason` / `silence_timeout_seconds` / `speech_seconds`, plus the transcript text as `response_body`) and ALWAYS triggers `target_agents`. The speech-to-text sibling of Talker (text-to-speech); read-only/observational, but its wrapped Multi-Turn tool IS captured in the Exec Report like every other `chat_agent_*` (2026-06-07 completeness contract).
- **Used for**: Transcribing speech as an unattended flow step — dictation, voice commands, turning a recorded clip or an audio file into text for a downstream Prompter/Summarizer/File-Creator. The inverse of Talker (which speaks text); Whisperer listens and writes it down.
- **Aimed at**: STT steps. `input_source` mic (DEFAULT — records the mic itself) or file (set `audio_file`). **Leave `record_seconds` at 0 for dictation** (the flow waits for the speaker to finish); set it only when the flow genuinely needs a fixed-length clip. `silence_timeout_seconds` widens/shortens the silence window, `silence_gate` (auto/on/off) forces the mode, `max_record_seconds` caps a gate that never fires, and `silence_threshold_db` (0 = measure the room automatically) retunes a noisy room. `engine` faster-whisper (default; `model` tiny/base/small/medium/large-v3/large-v3-turbo, `device` auto/cuda/cpu with guaranteed CPU fallback) or cloud-groq/cloud-openai (needs an API key). `language` "" auto-detects; `task: translate` outputs English. Pair with Parametrizer to carry the `{response_body}` transcript into a downstream agent, or a Forker to branch on `{status}` (transcribed/empty/engine_unavailable/error) or on `{stop_reason}` (silence/duration/max_duration/fixed_fallback).
- **Application example**: Starter → Whisperer (dictation: pass NO `record_seconds`, so it stops after 3.5 s of silence) → Parametrizer (map Whisperer's `{response_body}` into a Prompter `{question}`) → Prompter → Ender. Or a full voice loop: Starter → Whisperer → Prompter → Talker → Ender (listen → think → speak). ⚠️ In a LOOPING voice flow give the gate a ceiling you are happy to wait for (`max_record_seconds`), because an empty room only ends the turn after the silence window elapses.
- **⚠️ THE VOICE-COMMAND PATTERN (2026-09-12) — the transcript IS the instruction.** The chat surface had a catalog section for this (**VOICE COMMANDS**, cards #121/#122) until v1.96.1, when the microphone button beside Send replaced it; the canvas equivalent is a Parametrizer that copies Whisperer's `{response_body}` into the *instruction field* of the next agent rather than into a mere data field: `Starter → Whisperer → Parametrizer → <the agent that does the work> → Ender`. Three rules when you draw one. **(1)** Never set `record_seconds` — a spoken instruction has no length anyone can know in advance, and any number cuts the speaker off mid-sentence while still looking like it worked. **(2)** Put a **Forker on `{status}` before the working agent**: `empty` (nobody spoke) and `engine_unavailable` (no recogniser installed) must route to a Notifier/Ender, never onward — feeding a blank or missing transcript into a working agent is how a flow ends up executing something nobody said. **(3)** Keep the working agent a SAFE one unless the operator explicitly accepts otherwise; a canvas flow has no human to confirm an irreversible spoken instruction the way the chat does.
- **Pool name pattern**: `whisperer_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `input_source`: "mic" (mic = record the microphone itself; file = transcribe `audio_file`; "" = auto)
  - `audio_file`: "" (path to an audio file to transcribe when input_source is file)
  - `record_seconds`: 0 (**THE MODE SWITCH** — 0 = no duration given, so the SOUND GATE listens until the speaker stops; N = record exactly N seconds with the gate off)
  - `silence_timeout_seconds`: 3.5 (seconds of continuous silence that end a gated recording; the clock starts the moment the mic opens)
  - `silence_gate`: "auto" (auto = gate on when record_seconds is 0; on = force the gate even with a duration, which then acts as the ceiling; off = force a fixed recording)
  - `max_record_seconds`: 300 (hard ceiling for a gated recording — a gate with nothing to stop it never stops)
  - `silence_threshold_db`: 0 (0 = measure the room continuously and sit 9 dB above it, never above -50 dBFS; a NEGATIVE value forces a fixed threshold)
  - `device_index`: -1 (-1 = system default mic; 0/1/2/... = a specific input device)
  - `device_name`: "" (optional case-insensitive substring to pick the mic by name)
  - `sample_rate`: 0 (0 = capture at 16 kHz, the model rate; a non-zero rate is resampled)
  - `channels`: 1 (mono; clamped to the device max, multi-channel is downmixed to mono)
  - `input_gain_percent`: 100 (software input gain %, 100 = unity)
  - `engine`: "@config" (inherits `whisperer_engine`) (local; or cloud-groq / cloud-openai)
  - `model`: "@config" (inherits `whisperer_model`) (tiny/base/small/medium/large-v3/large-v3-turbo)
  - `device`: "auto" (auto = GPU if present else CPU; cuda/cpu force; auto-falls-back to CPU on any GPU failure)
  - `compute_type`: "auto" (float16 on GPU, int8 on CPU)
  - `language`: "" ("" = auto-detect; else an ISO code like "en")
  - `task`: "transcribe" (or translate → English)
  - `beam_size`: 5, `vad_filter`: true, `word_timestamps`: false
  - `cloud_api_key` / `cloud_base_url` / `cloud_model`: "" (cloud engines; key falls back to env GROQ_API_KEY/OPENAI_API_KEY)
  - `ollama_cleanup`: false, plus `ollama_url` / `ollama_token` / `cleanup_model` / `cleanup_instruction` (OPTIONAL transcript cleanup — Ollama does NOT transcribe)
  - `save_transcript`: true, `output_dir`: "" ("" = the user's Documents folder under TlamatiniTranscripts)
  - `target_agents`: [] (downstream agents to start after transcription)

### 73. FlowCreator
- **Purpose**: Generate a canvas-loadable `.flw` from a natural-language objective using current installed-agent contracts.
- **Pool name**: `flowcreator` (singleton, no inputs or outputs); also available through `chat_agent_flowcreator`.
- **Config**: `prompt`, `flow_filename`, `output_dir`, `llm.host`, `llm.model`, `llm.num_ctx` (65536 requested context), `llm.max_prompt_chars` (180000 character guard), `llm.repair_attempts` (2, range 0–3).
- Select capabilities from the full installed catalog, then design with global rules plus selected detailed references and schemas. The shipped catalog covers all 87 current agents. Deployment refreshes it from canonical contracts and config schemas without copying local configuration values or credentials. GUI-Manager is not installed.
- Validate all generated types/fields/references, Counter/Asker/Forker slots, AND/OR inputs, singleton/system wiring and Parametrizer mappings. Invalid plans receive bounded repair; final failures are reported rather than silently dropping edges. Explicitly wire Ender inputs; never auto-connect every leaf to every Ender.
- **Outputs**: `flow_creation_script.txt`, `flow_result.json`, `.flw`, and `INI_SECTION_FLOWCREATOR` with `model`, `status`, `flw_path`, `flow_filename`, `agent_count`, `connection_count`, `response_body`. Only publish success after the file was written; errors exit nonzero.
- Coverage guarantees catalog/reference/config-field availability, not successful execution of every external integration. Context limits depend on the configured provider; the character guard is not an exact tokenizer.

### 74. Blenderer
- **Purpose**: Drives a Blender instance via the OFFICIAL Blender MCP add-on's TCP socket (default localhost:9876 — the add-on must already be running inside Blender with "Online access" enabled and the server started). Unlike Unreal's verb dispatch, the Blender MCP wire format is a CODE-EXECUTION protocol — each run sends `{"type":"execute","code":<python>,"strict_json":<bool>}` and Blender runs that Python (which assigns a `result` dict). To avoid forcing hand-written Python for every task, Blenderer exposes a RICH ACTION CATALOG via its `command` field and captures the full Blender response into an `INI_SECTION_BLENDERER` block. Triggers `target_agents` on success OR error so the flow can branch on the section's `status` / `error`.
- **Used for**: Unattended inspection and manipulation of a Blender scene. The `command` is one of: PASSTHROUGH — `execute_code` (run arbitrary `bpy` Python via `params.code`, the universal escape hatch); READ-ONLY — `ping`, `scene_info`, `get_objects`, `get_object_detail` (`params.object_name`), `blendfile_summary`; MUTATING/OUTPUT — `create_object` (`params.type` cube/sphere/cylinder/cone/plane/monkey/torus, `params.name`, `params.location`), `delete_object` (`params.object_name`), `set_material` (`params.object_name`, `params.color` [r,g,b(,a)], `params.material`), `screenshot` (`params.output_path`), `render` (`params.output_path`). File outputs default under Tlamatini's Temp directory when `params.output_path` is omitted.
- **Aimed at**: Building visual 3D / game-asset workflows in Tlamatini that talk to a running Blender — procedural scene assembly, batch object creation + material assignment, render pipelines, "summarize this .blend", or "watch a log → build/colour something in Blender → render the result" loops via Raiser. Because Tlamatini speaks the add-on socket DIRECTLY (no `blmcp` bridge, no external LLM client), this is a far more integrated alternative to the bare chat client blender.org recommends. The visual-canvas counterpart of the wrapped `chat_agent_blenderer` Multi-Turn tool.
- **Application example**: A Starter triggers a Blenderer running `create_object` (`type='monkey'`, `name='Hero'`). A Parametrizer copies the created name into a second Blenderer running `set_material` with `color=[0.9,0.4,0.0]`. A third Blenderer runs `render` (output defaults under Temp). A final Notifier signals completion with the render path.
- **Pool name pattern**: `blenderer_<n>`
- **Starts other agents**: YES (always, regardless of Blender command status)
- **Config parameters**:
  - `host`: "localhost" (Blender MCP add-on host)
  - `port`: 9876 (Blender MCP add-on TCP port)
  - `command`: "scene_info" (one of the catalog commands: execute_code / ping / scene_info / get_objects / get_object_detail / blendfile_summary / create_object / delete_object / set_material / screenshot / render)
  - `strict_json`: false (when true Blender's `result` must be JSON-serializable or it errors)
  - `params`: {} (command-specific parameters — e.g. `{"type": "monkey", "name": "Hero", "location": [0,0,2]}` for create_object, or `{"code": "import bpy\nresult={'n':len(bpy.data.objects)}"}` for execute_code)
  - `connect_timeout`: 10 (TCP connect timeout in seconds)
  - `read_timeout`: 120 (response read timeout in seconds; raised to a per-command floor for render/execute_code/screenshot)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)


### 75. Editor
- **Purpose**: Makes a SURGICAL in-place edit to a single existing text file by replacing an EXACT string (`old_string`) with another (`new_string`) - the find-and-replace equivalent that changes a file WITHOUT rewriting it. By default `old_string` must be UNIQUE in the file (refuses on >1 match unless `replace_all: true`). Byte-exact (preserves line endings). Emits an `INI_SECTION_EDITOR` block (status edited/not_found/not_unique/noop/error + replacements) and ALWAYS triggers `target_agents` so a downstream Forker can branch on the outcome.
- **Used for**: Patching code/config/text located earlier in a flow - flip a flag, bump a value, rename a symbol in one place - without regenerating an entire file.
- **Aimed at**: Surgical, reviewable mutations of an existing file inside an unattended flow. Prefer Editor over File-Creator when the file already exists and only part of it should change. For binary-exact code edits pass `old_string_b64` / `new_string_b64` (base64).
- **Application example**: A File-Extractor locates a config file; a Parametrizer copies its path into an Editor running `old_string='debug: false'`, `new_string='debug: true'`; a downstream Forker branches on the section `status`.
- **Pool name pattern**: `editor_<n>`
- **Starts other agents**: YES (always, regardless of edit status)
- **Config parameters**:
  - `file_path`: "" (the file to edit)
  - `old_string`: "" (exact text to find; must be unique unless replace_all)
  - `new_string`: "" (replacement text)
  - `old_string_b64`: "" (base64 of old_string - overrides old_string; for code/backslashes)
  - `new_string_b64`: "" (base64 of new_string - overrides new_string)
  - `replace_all`: false (false = require a unique match; true = replace every occurrence)
  - `source_agents`: [] (upstream agents - for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)


### 76. Grepper
- **Purpose**: Read-only regex CONTENT search across a single file or a whole directory tree (the Claude-Grep equivalent). Returns matching lines as `file:line:match`. Pass `pattern` (a Python regex), `path` (file or dir), optionally `glob` (a file filter: `*.py` matches file names, `src/**/*.py` matches paths below `path`, and brace sets or lists like `*.{js,py}` or `*.py,*.js` work too), `case_insensitive`, `output_mode` (`content`/`files`/`count`/`lines`), and `max_results`. Prunes noise dirs (.git, node_modules, venv, __pycache__, dist, build) and skips binary/unreadable files. **`output_mode: 'lines'` is a second, distinct job: a VERBATIM READ of ONE file with NO pattern** - set `start_line`/`end_line` (1-based, inclusive; 0 = first/last) and `line_numbers` (false = also emit `content_b64`, a base64 copy of the exact bytes for a downstream Editor; true = each line prefixed `N: `). Use it to carry an exact region of a file into a downstream Editor. Emits an `INI_SECTION_GREPPER` block (pattern, path, glob, matches, files_searched, truncated, start_line, end_line, lines_returned, total_lines, content_b64, status matches/no_matches/listed/refused/not_found/error) and ALWAYS triggers `target_agents`.
- **Used for**: Locating where a symbol / string / pattern appears in a codebase or text tree before reading or editing it - the discovery step ahead of an Editor or File-Interpreter.
- **Aimed at**: Fast, dependency-free content discovery inside an unattended flow. Read-only, so safe to chain anywhere; prefer it over an Executer findstr/grep node.
- **Application example**: A Starter triggers a Grepper (`pattern='TODO'`, `path='C:/proj'`, `glob='*.py'`); a Parametrizer copies a matched file path into an Editor or File-Interpreter for follow-up.
- **Pool name pattern**: `grepper_<n>`
- **Starts other agents**: YES (always, regardless of match status)
- **Config parameters**:
  - `pattern`: "" (Python regular expression to search for)
  - `path`: "" (file or directory to search)
  - `glob`: "" (optional file filter, e.g. *.py, src/**/*.py, *.{js,py} or *.py,*.js)
  - `case_insensitive`: false
  - `output_mode`: "content" (content = file:line:match | files = paths only | count = per-file counts | lines = VERBATIM read of one file, no pattern)
  - `max_results`: 200 (cap on total matches, or on lines returned in `lines` mode)
  - `start_line`: 0 (`lines` mode only - 1-based inclusive start; 0 = first line)
  - `end_line`: 0 (`lines` mode only - 1-based inclusive end; 0 = last line)
  - `line_numbers`: true (`lines` mode only - true prefixes each line "N: "; false ALSO emits content_b64, a base64 copy of the exact bytes, which is what a downstream Editor old_string must be built from)
  - `source_agents`: [] (upstream agents - for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)


### 77. Globber
- **Purpose**: Read-only FILE discovery by glob/filename pattern under a directory (the Claude-Glob equivalent). Returns matching file paths, newest-first by default. Pass `pattern` (a glob like `*.py` or `**/*.md` - `**` searches recursively; brace sets like `**/*.{js,py}` and lists like `*.py,*.js` work too) and `path` (the base dir); optionally `sort_by` (`mtime`/`name`/`none`) and `max_results`. Returns files only (not directories). Emits an `INI_SECTION_GLOBBER` block (pattern, path, matches, truncated, status matches/no_matches/not_found/error) and ALWAYS triggers `target_agents`.
- **Used for**: Discovering which files exist or were recently changed before reading, grepping, or editing them - the enumeration step at the head of a file-processing flow.
- **Aimed at**: Fast, dependency-free file enumeration inside an unattended flow. Read-only; prefer it over an Executer dir/ls node.
- **Application example**: A Starter triggers a Globber (`pattern='**/*.log'`, `path='C:/logs'`, `sort_by='mtime'`); a Parametrizer copies the newest matched path into a File-Interpreter or Grepper for follow-up.
- **Pool name pattern**: `globber_<n>`
- **Starts other agents**: YES (always, regardless of match status)
- **Config parameters**:
  - `pattern`: "" (glob pattern, e.g. *.py or **/*.md; ** = recursive)
  - `path`: "" (base directory to search)
  - `sort_by`: "mtime" (mtime = newest first | name = alphabetical | none)
  - `max_results`: 500 (cap on returned files)
  - `source_agents`: [] (upstream agents - for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)

### 78. ESPHomer
- **Purpose**: Tlamatini's bridge to **ESPHome** (https://esphome.io) — the system that turns ESP32 / ESP8266 / RP2040 / BK72xx boards into smart-home devices from a SIMPLE YAML config (NO C++). On trigger it resolves the `esphome` CLI (auto-installing ESPHome via `pip` when absent), runs ONE capability selected by its `action` field as a direct `esphome` subprocess (or a stdlib op), captures the result into an `INI_SECTION_ESPHOMER` block (`action`, `tool`, `ok`, `returncode`, `success`, `config_path`, `name`, `port`, `stage`, plus a `response_body` carrying the `esphome` stdout/stderr). Always triggers `target_agents` (success OR failure) so the flow can branch on `{success}` / `{returncode}`.
- **Used for**: Authoring, validating, compiling, uploading (flashing) and OBSERVING ESPHome smart-home device firmware as unattended flow steps — **no IDE, no C++**. Like ESP32er (PlatformIO) and Arduiner (arduino-cli), and unlike STM32er's MCP server, ESPHome ships a complete CLI, so ESPHomer calls `esphome` directly. The `action` field selects ONE capability: environment/meta (`bootstrap`, `validate`, `version`); device YAML lifecycle (`new_config` — GENERATE a minimal valid device YAML, the headless replacement for the interactive `esphome wizard`; `write_config`, `read_config`, `config`, `clean`); build & flash (`compile`, `upload`, `run`, `list_artifacts`); serial/OTA HIL (`logs` — a bounded `esphome logs` drained for `monitor_seconds`); plus the one-call composite `scaffold_compile_upload` (author → config → compile → upload → logs in a SINGLE run).
- **Aimed at**: Building visual, repeatable smart-home device pipelines. Chain `new_config` (a phone-controlled light) → Parametrizer (carry `{config_path}` forward) → `config` → `compile` → `upload` → `logs` that proves it runs, with a Forker branching on `{success}`. **Zero-config**: leave `esphome_executable` blank and ESPHomer `pip install esphome` itself on first use — `action='bootstrap'` does this explicitly, so the user installs only the board USB driver. Before every compile/upload ESPHomer runs a **safety preflight** (validates `esphome` resolvable + a device YAML, and for upload/logs/run that a serial port is connected OR an OTA host is given in `port`) and REFUSES rather than run a build/upload that cannot succeed; `action='validate'` reports the whole environment without building. NOTE: the FIRST compile downloads the platform + toolchain (via PlatformIO under the hood) so it is slow. The visual-canvas counterpart of the `chat_agent_esphomer` Multi-Turn tool.
- **Application example**: Starter → ESPHomer (`action: new_config`, `config_path: C:/esphome/light/tlamatini-light.yaml`, `name: tlamatini-light`, `platform: esp32`, `board: esp32dev`) → Parametrizer (map `{config_path}` into the next node) → ESPHomer (`action: compile`) → Forker (branch on `{success}`) → ESPHomer (`action: upload`) → ESPHomer (`action: logs`, `monitor_seconds: 8`) → File-Creator (write the log output) → Ender.
- **Pool name pattern**: `esphomer_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `action`: "validate" (one of the capabilities listed above)
  - `esphome_executable`: "" (path to an existing `esphome` binary; **blank = zero-config auto-install**; set ONLY to point at a pre-installed ESPHome)
  - `auto_bootstrap`: true / `pip_install`: true / `auto_update`: false (zero-config bootstrap — pip-install/refresh ESPHome)
  - `preflight`: true (safety preflight — validate `esphome`/device YAML/serial port|OTA host and REFUSE a compile/upload that cannot succeed)
  - `config_path`: "" (path to the device `.yaml` — used by config/compile/upload/logs/clean/list_artifacts)
  - `content`: "" (write_config: full device YAML contents)
  - `name`: "tlamatini-light" / `platform`: "esp32" (esp32|esp8266|rp2040|bk72xx) / `board`: "" / `led_pin`: "" / `wifi_ssid`: "" / `wifi_password`: "" (new_config generator params)
  - `command_timeout`: 1200 (seconds for a single `esphome` run)
  - `port`: "" / `monitor_seconds`: 10 (upload/logs/run; "" port = esphome auto-detect; an IP/host in `port` = OTA upload)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the run)

### 79. Discoverer
- **Purpose**: Tlamatini's bridge to the **ProjectDiscovery** security-tool suite (https://github.com/projectdiscovery) for recon, attack-surface mapping and vulnerability discovery. On trigger it runs ONE tool selected by its `tool` field as a direct subprocess, captures the result into an `INI_SECTION_DISCOVERER` block (`tool`, `target`, `returncode`, `success`, `findings_count`, `json_path`, `pdcp_used`, `stage`, plus a `response_body` carrying the tool's stdout + saved JSON). Always triggers `target_agents` (success OR failure) so the flow can branch on `{success}` / `{findings_count}`.
- **Used for**: Subdomain enumeration, HTTP probing, port scanning, web crawling, template vulnerability scanning and CVE lookup as unattended flow steps. The `tool` field selects ONE: `subfinder` (passive subdomain enum, target=domain), `httpx` (HTTP probe/fingerprint, target=url/host), `naabu` (port scan, target=host/ip/cidr; CONNECT scan on Windows — no Npcap), `katana` (crawler, target=url), `nuclei` (template vuln scan, target=url/host), `cvemap` (CVE search — runs ProjectDiscovery's `vulnx` since cvemap's own API was retired Aug 2025; uses cvemap_id/cvemap_product/cvemap_severity/cvemap_limit); plus the meta actions `bootstrap` / `validate` / `update_templates` / `list_tools`. Like ESP32er/Arduiner it invokes each tool's own CLI directly (no MCP server).
- **Aimed at**: Building visual, repeatable recon/assessment pipelines, e.g. `subfinder` → Parametrizer (carry `{response_body}` / `{json_path}`) → `httpx` (probe the live hosts) → `nuclei` (scan them) → Forker on `{findings_count}`. **Zero-config**: leave `go_dir`/`tools_bin` blank and on the FIRST call Discoverer downloads a PRIVATE Go compiler into `<install_dir>/Go` and `go install`s the requested tool into `<install_dir>/Go/bin-tools` (no system Go, no PATH change; `tool: bootstrap` does this explicitly — the first run is slow, then cached). A fail-safe **preflight** requires a target for the scanning tools and REFUSES rather than mis-scan. **AUTHORIZED TARGETS ONLY** — subfinder/cvemap are passive, but httpx/naabu/katana/nuclei actively touch the target. The visual-canvas counterpart of the `chat_agent_discoverer` Multi-Turn tool.
- **Application example**: Starter → Discoverer (`tool: subfinder`, `target: example.com`) → Parametrizer (map `{response_body}` into a targets file) → Discoverer (`tool: httpx`, `targets_file: ...`) → Forker (branch on `{success}`) → Discoverer (`tool: nuclei`, `target: https://example.com`, `nuclei_severity: high,critical`) → File-Creator (write `{json_path}`) → Ender.
- **Pool name pattern**: `discoverer_<n>`
- **Starts other agents**: YES (always, success or failure)
- **Config parameters**:
  - `tool`: "subfinder" (subfinder|httpx|naabu|katana|nuclei|cvemap, or meta bootstrap|validate|update_templates|list_tools)
  - `target`: "" / `targets_file`: "" (one target, or a file of targets; targets_file overrides target)
  - `json_output`: true / `output_dir`: "" / `rate_limit`: 0 / `concurrency`: 0 / `command_timeout`: 1800 / `extra_args`: ""
  - subfinder: `subfinder_all_sources`: false / `subfinder_sources`: "" / `subfinder_include_ip`: false / `subfinder_provider_config`: ""
  - httpx: `httpx_probes`: "status_code,title,tech_detect" / `httpx_follow_redirects`: false
  - naabu: `naabu_ports`: "" / `naabu_top_ports`: "100" / `naabu_scan_type`: "c" (c=connect, Windows-safe; s=SYN needs Npcap)
  - katana: `katana_depth`: 3 / `katana_js_crawl`: true / `katana_headless`: false
  - nuclei: `nuclei_templates`: "" / `nuclei_severity`: "" / `nuclei_tags`: "" / `nuclei_template_ids`: "" / `nuclei_automatic_scan`: false
  - cvemap (runs `vulnx`): `cvemap_id`: "" / `cvemap_product`: "" / `cvemap_severity`: "" / `cvemap_limit`: 50
  - `pdcp_api_key`: "" (OPTIONAL ProjectDiscovery Cloud Platform key — set once via **Config ▸ Access Keys Wizard ▸ "Security Recon (ProjectDiscovery)"**; auto-injected from `config.json` on every run) / `cloud_upload`: false
  - `go_bootstrap`: true / `install_method`: "go" / `go_dir`: "" / `tools_bin`: "" / `go_version`: "1.24.5" / `auto_update`: false / `preflight`: true (private Go toolchain bootstrap + fail-safe gate)
  - `source_agents`: [] (upstream agents — for canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the run)

### 80. Video-Analyzer
- **Purpose**: Analyze recorded videos in three modes: `robotics` (default, conservative motion verdict), `transcription` (speech from audio tracks), or `summary` (visual evidence plus speech and detailed synthesis). Always set `analysis_type` explicitly for content tasks.
- **Robotics**: Camcorder/STM32er physical feedback loops retain the OpenCV motion gate, two independent vision interpreters and merger. `PASS_OK` requires both explicit passes; missing/disagreeing verdicts cannot pass. Branch on `TLM_VERDICT::PASS_OK` or `TLM_VERDICT::FAIL`; handle UNCLEAR/ANALYSIS_ERROR too.
- **Transcription**: Decode `audio_tracks: all` or comma-separated audio ordinals (`0,1`) from the VIDEO, using local faster-whisper with GPU auto/CPU fallback and timestamped segments. Never capture the microphone or call a vision model. `transcription.model`, `.language`, `.task`, `.device`, `.compute_type`, `.beam_size`, `.vad_filter`, `.word_timestamps`, `.chunk_seconds` configure recognition.
- **Summary**: Speech plus two independent observers per timestamped frame batch, distributed across the full clip, then hierarchical synthesis. Extract scenes, actions, readable text, topics, facts/numbers, procedures, decisions, action items and limitations. Static scenes are valid; no motion gate or robotics prompts. Sampling is bounded and not exhaustive; no speaker diarization or sound-event recognition.
- **Pool name pattern**: `video_analyzer_<n>`
- **Web links**: `video_pathfilenames` also accepts a WEB LINK (YouTube, youtu.be, Vimeo, any page yt-dlp supports, or a direct .mp4/.mp3 URL). The agent downloads it ITSELF into app Temp/video-analysis/downloads (transcription fetches only the sound) — never put an Executer/Pythonxer download step before it. A repeat run reuses the earlier download. The `download` block configures it: `enabled`, `download_dir`, `max_height: 720`, `max_filesize_mb: 0`, `timeout_seconds: 1800`, `auto_install`/`auto_update: true` (a private, self-updating yt-dlp in %LOCALAPPDATA%\Tlamatini\runtimes), `js_runtime`, `ffmpeg_location`, `cookies_from_browser`/`cookies_file` (only for videos that need a signed-in user). A failed download emits `status: error` with the cause in brackets (`[login_required]`, `[video_unavailable]`, `[network]`, `[timeout]`, `[unsupported_url]`, `[ytdlp_unavailable]`).
- **Config parameters**: `video_pathfilenames` accepts a file, wildcard, folder-newest, Camcorder pool name or web link (transcription also takes a plain audio file); `analysis_type` defaults to `robotics`; `audio_tracks` defaults to `all`; `summary_prompt` controls focus; `summary_language` controls output; `summary_frame_interval: 5`, `summary_max_frames: 120`, `summary_batch_size: 8`; `output_dir: ""` saves unique artifacts under app Temp/video-analysis. Robotics keeps `expected_motion`, `num_frames: 12`, `frame_sampling: uniform`, `motion_gate: true`, `motion_threshold: 2.0`, `roi`. Both visual modes inherit `interpreter_model_1`, `interpreter_model_2`, and `merging_model` from Config → Models using `"@config"`; initial defaults are gemma4:cloud, mistral-large-4:cloud, and deepseek-v4.1-flash:cloud. Preserve inheritance unless a model override is requested. Connection fields remain `llm.host` and `llm.token`. `source_agents`/`target_agents` remain canvas managed.
- **Parametrizer source**: `INI_SECTION_VIDEO_ANALYZER` retains all robotics fields and `response_body`; adds `analysis_type`, `analysis_token`, `duration_seconds`, `audio_status`, `audio_track_count`, `audio_tracks_analyzed`, `language`, `transcription_device`, `transcript`, `summary`, `transcript_path`, `segments_path`, `report_path`, `analysis_path`, `segments_json`, `warnings_json`, `metadata_json`, `source_url`, `source_title` (the last two name the web page of a downloaded video; empty for a local file). `transcript`/`summary` headers are single-line; the report body and artifacts retain multiline content. Content modes use `verdict: NOT_APPLICABLE` and empty `verdict_token`.
- **Content routing**: `TLM_ANALYSIS::TRANSCRIBED`, `SUMMARY_COMPLETE`, `NO_AUDIO`, `NO_SPEECH`, `PARTIAL`, `ERROR`. Never wait for a robotics PASS from these modes. Missing audio is valid for visual summaries; partial/error is not complete success.
- **Application examples**: Camcorder → Parametrizer (`output_path` → `video_pathfilenames`) → Video-Analyzer (`analysis_type: summary`) → Parametrizer (`summary` → PDFer `input_text`) → PDFer → Ender. For transcription, map Video-Analyzer `transcript` into Talker `input_text`. Give each Parametrizer one source, one target, and valid `_parametrizer_mappings`.
- **Starts other agents**: YES, always after structured output, including errors. Large results remain in `report_path`/`analysis_path`; wrapped results flag shortened fields in `promoted_fields_truncated`.
- **Full guide**: `agents/video_analyzer/README.md`.

### 81. Nmapper
- **Purpose**: Run LOCAL nmap security scans for recon / CTF against AUTHORIZED targets. Nmapper is USE-ONLY — it runs a real `nmap` the user installed themselves and NEVER bundles or redistributes nmap (nmap's NPSL forbids embedding it in a product without a paid OEM licence).
- **Used for**: An instant, zero-install local port/service scan on a Windows box — the CTF opener. It resolves an installed nmap (PATH → Program Files → a `%LOCALAPPDATA%\Tlamatini\nmap` copy); if none is found it REFUSES with install guidance, and `action: install` downloads + launches the OFFICIAL FREE nmap installer (admin/UAC; also brings Npcap). The DEFAULT is an unprivileged TCP connect scan (`-sT`, no Npcap, no admin); SYN `-sS` / `-O` / UDP `-sU` auto-downgrade to a connect scan on Windows without Npcap.
- **Aimed at**: Fast authorized recon pipelines. Distinct from **Kalier** (a remote Kali box via MCP-Kali-Server) and **Discoverer** (the ProjectDiscovery suite): Nmapper is the LOCAL, zero-install nmap.
- **Application example**: Starter → Nmapper (`action: quick`, `target: scanme.nmap.org`) → Parametrizer (map `{output_path}` into a File-Creator) → File-Creator (write the report) → Forker (branch on `{success}`) → Ender. **AUTHORIZED TARGETS ONLY.**
- **Pool name pattern**: `nmapper_<n>`
- **Parametrizer source**: emits `INI_SECTION_NMAPPER` with fields `action`, `target`, `scan_technique`, `ports`, `return_code`, `success`, `hosts_up`, `open_ports`, `npcap_present`, `xml_path`, `output_path`, `stage`, and body=`response_body`.
- **Starts other agents**: YES (always, success or failure — so a Forker can branch on `{success}` / `{open_ports}`)
- **Config parameters**:
  - `action`: "quick" (quick | full | top_ports | version | scripts | host_discovery | udp | custom | validate | install)
  - `target`: "" (host / IP / hostname / CIDR, e.g. `scanme.nmap.org`) / `targets_file`: "" (one target per line; overrides `target`)
  - `ports`: "" / `top_ports`: 1000 / `timing`: "T4" (T0..T5) / `min_rate`: 0
  - `scan_technique`: "connect" (connect | syn) / `version_detect`: true / `default_scripts`: true / `nse_scripts`: "" / `os_detect`: false / `skip_host_discovery`: true
  - `custom_args`: "" (action=custom; shell metacharacters rejected)
  - `nmap_executable`: "" (auto-resolve) / `auto_install`: false / `nmap_install_url`: "" / `nmap_version`: "7.99" / `preflight`: true / `command_timeout`: 900 / `output_dir`: ""
  - `source_agents`: [] (upstream agents — canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the scan)

### 82. PDFer

- **Purpose**: Author a PDF from an answer, Markdown, HTML, plain text, images or existing PDFs. PDFer composes documents; File-Extractor/File-Interpreter read them.
- **Used for**: The document deliverable at the end of a reporting flow. Uses the already bundled Markdown, xhtml2pdf, PyMuPDF, ReportLab, Pillow and pypdf libraries and installed fonts.
- **Application example**: Starter → File-Interpreter → Parametrizer (map `{response_body}` to `input_text`) → PDFer (`mode: markdown`, `nuance: science`, `style: cosmic_nebula`) → Ender. For images, map Shoter's `{output_path}` into `images` and use `mode: mixed`.
- **Pool name pattern**: `pdfer_<n>`.
- **Parametrizer source**: Emits `INI_SECTION_PDFER` with `mode`, `source_type`, `output_path`, `output_dir`, `filename`, `page_count`, `bytes`, `images_used`, `engine`, `nuance`, `nuance_confidence`, `nuance_source`, `style`, `style_family`, `palette`, `predominant_color`, `background_mode`, `font_pairing`, `decorations`, `overlaps`, `layout_clean`, `repairs`, `status`, plus body=`response_body`. Carry `{style}` and `{predominant_color}` into another PDFer to keep reports visually consistent.
- **Starts other agents**: YES, on success, failure and refusal. Forker can branch on `{status}`, `{page_count}` or `{layout_clean}`. `status: created` proves creation only; check `layout_clean` and `response_body` before delivery. A blank audit field is not a pass, `overlaps: 0` does not exclude other findings, and `repairs` lists attempted layout adjustments rather than certifying the document. PDFer has no `success` contract field.
- **Choose purpose and appearance separately**: `nuance` has 20 semantic treatments; `style` has 24 explicit identities across playful/nursery, cyberpunk, cosmic, electronics and Tlamatini families. `style: auto` retains automatic design. Use `style: kawaii_cloud`, `baby_dream`, `cyberpunk`, `astral_atlas`, `circuit_board` or `tlamatini_celestial`, or discover all IDs and aliases with `mode: styles`. Names are normalized exact matches, not inferred from prose. An unknown style retains the semantic theme with a diagnostic.
- **Catalog operation**: `mode: styles` needs no content and writes no PDF; its `status: inspected` means the catalog was returned. Do not wire its empty `output_path` as a document attachment. `mode: validate` probes backends; `mode: info` inspects a PDF.
- **Decoration and layout**: A selected style never raises the semantic decoration ceiling. Legal, clinical and financial treatments have no ornament; `decorations` can only lower the ceiling. Rich styles can use original vector cover artwork. Atelier measures cover/table text, keeps artwork away from opaque cover text, wraps unbroken tokens without changing their characters, and continues long title/subtitle content onto later pages. Repeated footer notes may ellipsize. Read audit findings before claiming a clean layout; creation status alone is insufficient.
- **Config parameters**:
  - `mode`: `auto` (default), `markdown`, `html`, `text`, `images`, `mixed`, `merge`, `info`, `validate`, `styles`. Auto detects HTML-looking text, images-only, text with images, or Markdown.
  - `input_text`: literal Markdown/HTML/plain text; `input_file`: an alternative .md/.txt/.html source or a PDF for info; `images`: image paths; `input_pdfs`: PDFs to append in merge mode.
  - `title`, `subtitle`, `author`: cover/metadata; `page_size`: A4, Letter, Legal, A3, A5 or Tabloid; `orientation`: portrait/landscape; `margins_mm`: 18 by default.
  - `toc: false`, `cover: true`, `page_numbers: true`, `footer_note: ""`.
  - `nuance: ""`: detect purpose, or explicitly select `scientific_dark`, `academic_paper`, `software_manual`, `engineering_spec`, `business_report`, `financial_ledger`, `legal_instrument`, `medical_clinical`, `security_briefing`, `data_analysis`, `editorial_feature`, `creative_literary`, `marketing_brochure`, `educational_course`, `government_policy`, `historical_archive`, `culinary_recipe`, `personal_letter`, `presentation_deck` or `minimal_note`. English/Spanish aliases such as science, paper, legal and receta work.
  - `style: auto`: semantic design by default, or a signature ID/alias. Prefer this field for a requested visual look; keep `nuance` for document purpose. Existing semantic aliases retain their meaning: `nuance: astronomy` is scientific_dark, while `style: astronomy` is astral_atlas.
  - `predominant_color: ""`: derive the palette from one named/hex/rgb/hsl/oklch color while keeping the style's motif and type. Per-role `accent_color`, `text_color`, `background_color`, `heading_color`, `link_color`, `table_header_color` and `rule_color` override the style/seed before final contrast repair.
  - `background_mode: auto` (auto/dark/light); `font_pairing: ""` (scholarly, technical, technical_mono, corporate, editorial, literary, legal, promotional, dense, friendly, neutral); `font_size: 0` and `scale_ratio: 0` retain design defaults; `justify: null` retains the resolved design's justification.
  - `decorations: auto` (auto/none/restrained/moderate/rich); `ornament: ""` retains the design's program, or selects an existing ornament program.
  - `engine: auto` (auto/atelier/legacy); `css: ""`. Custom CSS with auto selects legacy xhtml2pdf. Signature styles apply to atelier text/HTML/mixed composition; image-only layouts and existing merged pages retain their design.
  - `layout_audit: true`: reopens the finished atelier PDF and reports actual overlap, off-sheet, blank-page and contrast findings.
  - `document_language`: en/es, localizing only PDFer's labels and fallback title; never translates the source.
  - `image_layout: one-per-page` (one-per-page/fit/grid); `image_caption: true`; `grid_columns: 2`; `max_image_px: 1600`.
  - `ollama_polish: false` and `ollama_design: false`; optional `ollama_url`, `ollama_model`, `ollama_token`, `ollama_prompt`, `ollama_timeout: 180`. Failed optional consultation preserves the existing content/design.
  - `output_dir: ""`: Documents known-folder/TlamatiniPDF; `filename: ""`: timestamped; `overwrite: false`: suffix collisions.
  - `preflight: true`; `command_timeout: 300`; `source_agents: []`; `target_agents: []`.
- **Reference**: [Full style catalog, examples, result contract and dated verification](../pdfer/STYLES.md). The developer gallery/atlas are regenerable ignored outputs, not runtime assets.

### 83. LaTeXer
- **Purpose**: TYPESET LaTeX into a PDF. LaTeXer is the TYPESETTING sibling of PDFer — PDFer COMPOSES a PDF from Markdown/HTML/images, LaTeXer TYPESETS one from `.tex` source, with real mathematics, bibliographies, cross-references and an index.
- **Used for**: Any deliverable where typographic quality or mathematics matters — a paper, a thesis chapter, a beamer deck, a formula-heavy report — and for authoring/inspecting/repairing `.tex` sources. It natively embeds the whole `mcp-latex-server` capability surface (create / template / edit / read / list / validate / structure / compile) with NO MCP server and no extra dependency.
- **Aimed at**: The LAST hop of a scientific or academic flow. Choose PDFer when the source is Markdown/HTML/images; choose LaTeXer when the source is LaTeX or the output needs real equations, citations or an index. NEVER hand-roll a `pdflatex` invocation through Executer/Pythonxer — LaTeXer already handles the multi-pass convergence, the bibliography and the log parsing.
- **Compiler requirement**: PDF compilation needs an installed TeX distribution; MiKTeX is recommended (https://miktex.org/download) for on-demand package installation. TeX Live / MacTeX are also detected; the `acquire` repair rung can attempt installation through an available `tlmgr`. Missing engines produce a structured compilation refusal. `list_styles` works without probing TeX; source authoring also does not require a compiler.
- **Application example**: Starter → upstream agent (produce LaTeX, not Markdown) → Parametrizer (map `{response_body}` into `input_text`) → LaTeXer (`action: compile`, `title: Weekly Report`) → Forker (require `status: compiled` and `success: true`) → downstream delivery → Ender. For complex source, prefer an existing `tex_path` or correctly encoded `input_text_b64`; do not put plain text into a base64 field. A second common shape is Starter → LaTeXer (`action: compile_project`, `project_dir: <a folder of .tex files>`) → Forker (branch on `{success}`) → Ender.
- **Styled flow example**: Starter → LaTeXer (`action: scaffold_compile`, `template: report`, `style: quetzal_supernova`, `style_mode: print`, LaTeX `content`) → Forker (inspect `status`/`success`) → Ender. Keep `style_cover: false` as a boolean. `template` controls structure; `style` controls appearance. Unknown styles refuse, and selection is never inferred from body prose.
- **Catalogue results**: `list_styles` emits `status: listed`, `success: true`, `style_count: 30`, `distribution: not_probed`, with JSON in `response_body`; it does not create a PDF. Design metadata is not compilation evidence. For compiled output, use `output_path` only after checking the operation result. [Complete style guide](../latexer/STYLES.md).
- **Pool name pattern**: `latexer_<n>`
- **Parametrizer source**: emits `INI_SECTION_LATEXER` with fields `action`, `engine`, `distribution`, `tex_path`, `project_dir`, `output_path`, `output_dir`, `filename`, `page_count`, `bytes`, `passes`, `bibliography`, `errors`, `warnings`, `success`, `status`, `style`, `style_family`, `style_mode`, `style_count`, and body=`response_body`.
- **Starts other agents**: YES (always — success, failure OR a fail-safe refusal — so a Forker can branch on `{status}` / `{success}` / `{errors}`).
- **Spacing and pagination**: Use `style_spacing: compact` for tighter generated styled documents without shrinking text. Supplied headings/front matter own their structure: avoid empty Introduction chapters or duplicate contents. For an existing complete source, inspect and edit deliberately. Distinguish paragraph/list/table/listing spacing from report abstracts, title pages, chapter breaks, forced page breaks, floats and oversized unbreakable blocks. Fix the actual cause without dropping content or globally collapsing blank lines. A layout correction requires inspecting the affected rendered pages; text extraction cannot verify spacing.
- **Continuous reports**: For a newly authored continuous report, prefer `article` with sections when chapter-opening pages are not requested. Compact spacing intentionally retains chapter breaks; identify the intended structure before editing an existing document.
- **Compilation result gate**: `compiled` with `success: true` and zero errors is a clean compile; deliver it and stop once the requested content and layout are verified. `compiled_with_errors` and `degraded` both have `success: false` even when `output_path` exists. `degraded` means blocks were removed to rescue a partial PDF; preserve that distinction and route the report for review. Source creation (`created`) and catalog/inspection success do not mean a PDF was compiled. LaTeXer has no normal `layout_clean` field: inspect overflow warnings and any requested visual evidence separately.
- **Unsettled contents/references**: If `created_with_findings` and `success: false` report that convergence exhausted `max_passes`, inspect the diagnostics and rerun with enough passes (maximum 10). The PDF and auxiliary files are preserved. Do not rewrite or bisect content solely because another convergence pass is needed.
- **Repair ladder**: in order, `lint`, `preamble`, `rules`, `log_directed`, `acquire`, `engine_swap`, `model`, `bisect`. Early static fixes precede compilation; subsequent rungs follow failures. Repairs normally use a sibling `.latexer-fixed.tex`, and failing model rewrites are discarded. A model timeout/unreachable endpoint prevents destructive bisect. The compile INI also emits repair/quarantine counts, but the current Parametrizer contract above does not expose `{repairs}` or `{quarantined}` for LaTeXer; branch on `{status}`/`{success}` and read the repair details from `{response_body}`.
- **Config parameters**:
  - `action`: "compile" (compile | compile_project | scaffold_compile | create_file | create_from_template | edit_file | read_file | list_files | validate_tex | structure | clean | validate | install | list_styles)
  - `tex_path`: "" (a single .tex file) / `project_dir`: "" (a folder holding a .tex set) / `main_file`: "" (empty = auto-detect the master document)
  - `input_text`: "" (raw LaTeX — this is the field a Parametrizer usually writes into. A bare FRAGMENT works: with `auto_preamble` it is wrapped in a generated preamble)
  - `input_text_b64`, `content_b64`, `find_text_b64`, `replace_text_b64`: optional UTF-8 base64 counterparts; a supplied, successfully decoded nonempty encoded field takes precedence. Decode failures are logged and retain the literal field. Use them for multiline TeX, tables, TikZ and literal backslashes. Body and metadata are LaTeX, so escape literal special characters; base64 preserves bytes but does not convert prose into TeX.
  - `auto_preamble`: true / `recursive`: true
  - `documentclass`: "article" / `class_options`: "" / `title`: "" / `author`: "" / `date`: "" / `packages`: [] / `geometry`: "margin=2.5cm" / `content`: ""
  - `template`: "article" (article | report | book | beamer | letter | cv | homework | spanish-article)
  - `style`: "" preserves legacy output. `list_styles` lists 30 identities without requiring TeX: editorial (`scholarly`, `swiss`, `atelier`), playful (`cute_candy`, `baby_blush`, `baby_sky`, `storybook`, `lullaby`), cyberpunk (`cyberpunk`, `neon_noir`, `holographic`, `synthwave`), cosmic (`cosmic_nebula`, `astral_atlas`, `lunar_minimal`, `solar_flare`, `aurora`, `deep_space`), electronics (`circuit_board`, `blueprint`, `quantum_chip`, `oscilloscope`), Tlamatini (`aztec_obsidian`, `quetzal_jade`, `tlamatini_celestial`, `xeno_codex`, `alien_biolume`, `solar_codex`, `obsidian_portal`, `quetzal_supernova`). Styles apply to generated sources: `scaffold_compile`, `create_from_template`, `create_file`, or `compile` with a bare fragment. Omit style for an existing complete .tex/project.
  - `subtitle`: "" / `style_mode`: "screen" (screen | print) / `style_decoration`: "rich" (none | restrained | rich) / `style_cover`: true / `style_spacing`: "normal" (normal | compact; generated styled documents/fragments only, compact unsupported for Beamer) / `predominant_color`: "" (optional #RRGGBB seed, text contrast corrected afterwards). Metadata and body remain LaTeX. Prefer `content_b64` for complex styled bodies. Styles use portable TikZ artwork, Latin Modern fonts, coordinated body pages and separate Beamer recipes. Beamer scaffolds expect frame-body content, not a complete sequence of frames; use complete source without a style override for explicit frames. `style_cover: false` removes the Beamer illustration while retaining its title frame.
  - `document_language`: "en" (en | es — picks babel for the scaffolds LaTeXer generates; it never translates your content)
  - `edit_mode`: "replace" (replace | insert_before | insert_after | append | prepend) / `find_text`: "" / `replace_text`: "" / `replace_all`: false
  - `engine`: "pdflatex" (pdflatex | xelatex | lualatex)
  - `use_latexmk`: "auto" (auto = use latexmk when it actually RUNS — note it is a Perl script and most Windows boxes have no Perl, in which case LaTeXer's own convergence loop is used automatically)
  - `auto_install_packages`: true (MiKTeX only — installs a missing .sty on demand mid-compile; THE reason MiKTeX is recommended)
  - `max_passes`: 5 / `bibliography`: "auto" (auto | biber | bibtex | none) / `build_index`: true / `build_glossaries`: true
  - `repair`: true; `repair_rungs`: [] (all eight; supply rung names to select a subset); `repair_write_back`: false (preserve the original .tex; true edits in place).
  - `repair_model`: "@config" (inherits `latexer_model`); `""` disables model repair. `repair_model_timeout`: 600 seconds; `repair_bisect_max_probes`: 14 (each probe may compile). To prevent package acquisition, disable both `auto_install_packages` and the `acquire` rung; that rung can retry MiKTeX with its installer enabled. To require no content quarantine, omit `bisect` from a nonempty rung list.
  - `shell_escape`: false (⚠️ LEAVE OFF — it lets a .tex execute arbitrary commands via \write18)
  - `latex_executable`: "" / `latexmk_executable`: "" / `biber_executable`: "" / `bibtex_executable`: "" / `makeindex_executable`: "" (all empty = auto-resolve, MiKTeX first)
  - `output_dir`: "" (empty = Documents/TlamatiniLaTeX) / `filename`: "" (empty = a timestamped name) / `overwrite`: false / `keep_aux`: false / `open_pdf`: false
  - `projects_dir`: "" (empty = <app>/Templates/LaTeXer — where scaffolded projects are created)
  - `preflight`: true (fail-safe: REFUSE rather than mis-typeset) / `command_timeout`: 600 (per external tool invocation, not the whole multi-pass/repair run) / `max_log_chars`: 20000
  - `miktex_install_url`: "https://miktex.org/download/win/basic-miktex-x64.exe" (used by `action: install`)
  - `source_agents`: [] (upstream agents — canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the typesetting run)

### 84. NetSpeed-Calculator
- **Purpose**: MEASURE THIS MACHINE'S REAL INTERNET CONNECTION and report the answer WITH its error bar — download, upload, latency, jitter, packet loss and BUFFERBLOAT — using RFC 6349 methodology against SEVERAL keyless public providers at once (Cloudflare, Ookla, Fast.com/Netflix, LibreSpeed, Hetzner, CacheFly; no API key, no login, no account).
- **Used for**: Answering "how fast is my internet", "why are my video calls choppy" (bufferbloat is the usual culprit and it is graded A+ to F), and any scheduled link-quality audit. It runs N parallel TCP streams per provider, DISCARDS the slow-start ramp, samples d(bytes)/dt rather than total/elapsed, rejects outliers with Tukey fences, and FUSES the providers with a DerSimonian-Laird random-effects meta-analysis that publishes a 95% confidence interval and an I² heterogeneity figure.
- **Aimed at**: Defensible measurement rather than a flattering number. One CDN can be fast for reasons that have nothing to do with the link; several INDEPENDENT providers agreeing is evidence, and several disagreeing (high I²) is a peering story the report tells you about instead of hiding. NEVER hand-roll a speed test through Executer/Pythonxer — the ramp discard, the derivative sampling and the fusion are the whole point.
- **Application example**: Starter → Croner (03:00 daily) → NetSpeed-Calculator (`action: latency`, low-bandwidth health check) → Forker (pattern_a `success: True` → Parametrizer → Emailer with the report; pattern_b `success: False` → Notifier "the link is down") → Ender. Use `action: full` only in a separately authorized low-frequency flow because each run commonly transfers 100-200 MB and a canvas flow has no interactive Ask-Execs prompt.
- **Pool name pattern**: `netspeed_calculator_<n>`
- **Parametrizer source**: emits `INI_SECTION_NETSPEED_CALCULATOR` with fields `action`, `status`, `success`, `providers_attempted/ok/failed`, `download_mbps`, `upload_mbps`, `download_ci95`, `upload_ci95`, `latency_ms`, `jitter_ms`, `packet_loss_pct`, `bufferbloat_ms`, `bufferbloat_grade`, `aggregation`, `heterogeneity_i2`, `samples`, `isp`, `client_ip`, `server_location`, `json_path`, `stage`, and body=`response_body`.
- **Starts other agents**: YES (always, success or failure — so a Forker can branch on `{success}` / `{bufferbloat_grade}`)
- **⚠️ CONSUMES REAL BANDWIDTH**: a default full run moves roughly 100-200 MB. On a metered or capped link that costs money, and it will briefly slow everything else on the network. Do NOT schedule it more often than the user asked for, and do not re-run it to "double-check".
- **Config parameters**:
  - `action`: "full" (full | download | upload | latency | validate | providers — `validate` probes provider reachability and `providers` only lists the catalog; neither runs throughput transfers)
  - `providers`: "cloudflare,ookla,fast,librespeed,hetzner" (comma-separated; `cachefly` is also available. Upload-capable: cloudflare, ookla, librespeed)
  - `min_successful_providers`: 2 (below this the run reports a partial result honestly rather than a confident one)
  - `parallel_streams`: 6 (concurrent TCP flows per provider per direction) / `test_duration_seconds`: 10 (steady-state window) / `warmup_seconds`: 2 (slow-start ramp, DISCARDED)
  - `sample_interval_seconds`: 0.25 (d(bytes)/dt slice size) / `max_bytes_per_stream`: 100000000 / `upload_payload_mb`: 8 / `request_timeout`: 30
  - `latency_samples`: 12 / `measure_bufferbloat`: true (RTT under load → the A+..F grade)
  - `outlier_rejection`: "tukey" / `trim_percent`: 10 / `confidence_level`: 0.95
  - `aggregation`: "inverse_variance" (upgraded to DerSimonian-Laird random-effects automatically when providers disagree) / `heterogeneity_i2_threshold`: 50
  - `preflight`: true (fail-safe: REFUSE rather than mis-measure) / `command_timeout`: 300
  - `output_dir`: "" (empty = <app>/Temp/NetSpeedCalculator) / `save_json`: true (the full artifact: per-provider detail + raw samples)
  - `source_agents`: [] (upstream agents — e.g. a Croner deciding WHEN to measure)
  - `target_agents`: [] (downstream agents to start after the measurement — e.g. a Forker)

### 85. PPTXer
- **Purpose**: AUTHOR a PowerPoint presentation. PPTXer is the DECK COMPOSER — the third member of the document family (PDFer COMPOSES a PDF, LaTeXer TYPESETS one, PPTXer BUILDS the slides).
- **Used for**: Turning text a previous agent produced — a Summarizer digest, a File-Interpreter reading, a Crawler result, Tlamatini's own answer — into ONE finished `.pptx` carrying embedded images (including images fetched from the INTERNET), video, audio, native editable diagrams, real tables and generated artwork. It needs NO installation: python-pptx + Pillow already ship with Tlamatini.
- **Aimed at**: The LAST hop of a presentation flow, and built above all for MARKETING and GAMING work — launch decks, tournament recaps, trailer beat-sheets, pitch decks, campaign reports, status reviews. Choose PPTXer when the deliverable is something a person will PRESENT; choose PDFer when it is something they will READ; choose LaTeXer when it needs real mathematics. NEVER hand-roll a `.pptx` through Executer/Pythonxer.
- **Application example**: Starter → Crawler (gather the launch material) → Parametrizer (map `{response_body}` into PPTXer's `input_text`) → PPTXer (`nuance: esports_tournament`, `predominant_color: "#12E2A3"`) → Forker (check status, audit evidence and required media) → downstream delivery → Ender. A second common shape is Starter → Shoter → Parametrizer (map `{output_path}` into PPTXer's `images`) → PPTXer → Ender.
- **Pool name pattern**: `pptxer_<n>`
- **Parametrizer source**: emits `INI_SECTION_PPTXER` with fields `action`, `status`, `success`, `output_path`, `output_dir`, `filename`, `slide_count`, `shape_count`, `images_embedded`, `videos_embedded`, `tables`, `charts`, `diagrams`, `generated_art`, `nuance`, `nuance_confidence`, `palette`, `predominant_color`, `font_display`, `font_body`, `font_families`, `shapes_measured`, `render_tier`, `slides_rendered`, `ground_truth`, `layout_clean`, `overlaps`, `text_overflows`, `bytes`, `elapsed_seconds`, `stage`, and body=`response_body`.
- **Starts other agents**: YES (always — success, failure OR a fail-safe refusal — so a Forker can branch on `{status}` / `{layout_clean}` / `{ground_truth}`)
- **IT LOOKS AT THE SLIDES IT WROTE**: PPTXer measures the installed font face, tracking, line spacing, and insets, trial-composes dense content, and uses continuation slides to retain complete text. It audits the saved geometry, grouped text/table cells, native PowerPoint bounds when available, and contrast against rendered backgrounds. Check `{layout_clean}`, `{ground_truth}`, and report confidence together; route `created_with_findings` to review. Approximate previews are identified separately. Native rendering uses a bounded worker, and cleanup may terminate only Office processes attributable to that worker.
- **Result gate and rendering**: `success: true` also accompanies `created_with_findings`, so it is insufficient for delivery. Check `layout_clean`, `response_body` confidence, skipped/error measurements, and `slides_rendered` against `slide_count` when claiming full rendering. Header `ground_truth` identifies the renderer, not a complete clean audit. Missing audit results do not pass. `render: auto` tries PowerPoint, LibreOffice and then an approximate Pillow preview; native apps are optional for creating a deck. `render: none` skips slide images, while `layout_audit: true` still checks geometry. Required omitted media must be reported. `outline`/`info`/`fonts` return `listed`, `validate` returns `validated`, and none creates a new deck; read the validate report for unavailable optional backends. Existing-deck `render`/`audit` return `ok` or `findings`.
- **THE LOOK IS COMPUTED FROM THE CONTENT**: PPTXer classifies the deck before building it, so in most flows you set NOTHING and still get a treatment that suits the subject — a tournament deck comes out loud and neon, an investor pitch confident and clean, a safety briefing plain with no ornament at all. Two overrides matter when you are designing a flow deliberately:
  - `nuance` — force an original content treatment (`product_launch`, `esports_tournament`) or an explicit visual style (`blueprint`, `botanical`, `swiss_editorial`). Empty retains automatic classification. There is no separate `style` parameter or style-catalog action; use the linked style guide.
  - `predominant_color` — pass a brand colour ONCE, and consider carrying it between decks: `PPTXer → Parametrizer (map {predominant_color} into the next PPTXer) → PPTXer` keeps a multi-part deck visually consistent instead of each part choosing its own palette.
- **Config parameters**:
  - `input_text`: "" (the Markdown / outline / JSON the deck is built from — this is the field a Parametrizer usually writes into)
  - `input_file`: "" (OR a path to a .md / .txt / .json / .html file) / `input_format`: "auto" (auto | markdown | text | outline | json)
  - `action`: "create" (create | outline — the slide PLAN only, nothing written | render | audit | info | fonts | validate) / `pptx_path`: "" (the existing deck, for render / audit / info)
  - `title` / `subtitle` / `author` / `kicker`: "" (cover text; empty = taken from the content's first heading)
  - `slide_size`: "16:9" (16:9 | 16:10 | 4:3 | a4_land | a4_port | letter | square | vertical | cinema | ultrawide) / `margin_pt`: 48 (safe area used during placement and checked by the saved-geometry audit)
  - `nuance`: "" (empty = DETECT from the content using the original 24 treatments, EIGHT built for GAMING and EIGHT for MARKETING: esports_tournament | game_design_doc | game_trailer_beat | cyberpunk_tech | fantasy_lore | retro_arcade | military_tactical | streamer_kit | product_launch | brand_story | campaign_report | startup_pitch | sales_enablement | luxury_brand | social_media_kit | event_keynote | corporate_update | technical_architecture | research_findings | training_course | project_status | financial_disclosure | legal_compliance | safety_briefing. English and Spanish aliases work. There are 36 named treatments overall: the original 24 plus 12 explicit styles. New keys: swiss_editorial, warm_editorial, midnight_luxe, botanical, oceanic, blueprint, terracotta, nordic_frost, bauhaus, lavender_studio, monochrome_ink, sunset_coral. Display names work too. An explicit value WINS over detection.)
  - `predominant_color`: "" (ONE colour — "#RRGGBB", "rgb(...)", "hsl(...)", "oklch(...)" or a name like "cyberpunk" / "neon" / "obsidian" / "teal" — from which the WHOLE palette is derived in OKLab, with the nuance still choosing the register)
  - `accent_color` / `text_color` / `background_color` / `heading_color` / `link_color` / `table_header_color` / `rule_color`: "" (per-role overrides; each wins over the nuance and over `predominant_color` before final contrast correction) / `background_mode`: "auto" (auto | dark | light)
  - `font_pairing`: "" (17 pairings: swiss | blueprint | esports | cyberpunk | arcade | fantasy_rpg | military_tactical | brand_bold | startup_pitch | luxury | editorial | friendly_consumer | corporate | technical | scientific | minimal | brutalist — resolved against the typefaces actually INSTALLED on this machine, so Terminator, Nasalization, Verdana, Times New Roman, Courier New and every other PowerPoint/Word face is used when present and degraded sanely when not) / `font_size`: 0 (0 = the density's own) / `scale_ratio`: 0 / `density`: "" (minimal | low | medium | high)
  - `decorations`: "auto" (auto | none | restrained | moderate | rich — SAFETY, not taste: it can only LOWER the ceiling PPTXer computed from the content, never raise it, and a financial_disclosure / legal_compliance / safety_briefing deck gets none regardless) / `ornament`: "" (hex_grid | circuitry | glitch_scan | pixel_grid | runic_border | tactical_grid | particle_burst | gradient_mesh | corporate_band | thin_rule | blob_shapes | soft_shapes | spotlight | constellation | wave_field | none) / `generate_art`: true
  - `images`: [] (local paths OR http(s) URLs — PPTXer FETCHES them and embeds the bytes; markdown `![](...)` works too) / `video`: "" (ONE hero video: .mp4/.m4v/.mov/.wmv/.avi) / `audio`: "" (.mp3/.wav/.m4a/.wma) / `max_image_px`: 1920 / `fetch_timeout`: 25 / `max_media_bytes`: 67108864 / `allow_private_hosts`: false (⚠️ LEAVE FALSE — private, loopback and link-local addresses are refused and every redirect hop is re-validated)
  - `render`: "auto" (auto | powerpoint — ground truth, its own renderer | libreoffice | preview — PPTXer's own Pillow preview, always available | none) / `render_width`: 1600 / `render_timeout`: 240 / `layout_audit`: true (re-open the SAVED deck and MEASURE it) / `save_slide_images`: true
  - `slide_numbers`: true / `footer_note`: "" / `notes`: "" (deck-level speaker notes)
  - `ollama_design`: false / `ollama_outline`: false (both OFF by default — the deterministic path is already complete, validated and audited, so the model is an upgrade rather than a dependency, and a deck that renders differently every time is one nobody trusts) / `ollama_url` / `ollama_model` / `ollama_token` / `ollama_timeout`: 180
  - `output_dir`: "" (empty = Documents/TlamatiniPPTX) / `filename`: "" (empty = a timestamped name) / `overwrite`: false
  - `preflight`: true (fail-safe: REFUSE rather than write an empty or wrong deck) / `command_timeout`: 600
  - `source_agents`: [] (upstream agents — canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the deck is built)
- **Full-text verification and cleanup:** 256 characters is a stress-test field length, not a content cap. Long cards, tables, columns, timelines, and bullets may continue across slides. The recorded 126-test run includes all 12 styles in three-format long-card cases; the native new-style corpus covers 151 slides in 16:9. Read [the style and visibility guide](../pptxer/STYLES.md) for exact scope, tolerances, commands, and the disposable generated-output policy.


### 86. Terminater
- **Purpose**: Raise and drive REAL `cmd.exe` / PowerShell terminals that the USER can watch, interrupt, answer and take over. The visible sibling of Executer: Executer runs a command and returns text; Terminater types it into a terminal shown in Tlamatini's Terminals area (Views ▸ Terminals) and then reads the answer back.
- **Used for**: Anything the user should SEE or supervise — walk-throughs, demos, Step-by-Step setup, installers or tools that ask questions (`ssh`, a Python REPL, `winget`, `npm init`), CMD beside PowerShell (tiled), and commands that need a parameter or secret only the user can supply (`<<USER:hint>>` hand-over).
- **Aimed at**: Flows with a person in the loop. Prefer Executer when nobody needs to watch and only the text matters. Tlamatini TYPES every key like a person (default 50 wpm, 20–250), never pastes, so a long command is slow ON PURPOSE — do not split or shorten commands to save time.
- **Application example**: Starter → Terminater (`action: run`, `kind: powershell`, `text: "Get-ChildItem | Select-Object -First 5 Name"`) → Forker (branch on `{status}` / `{exit_code}`) → Ender. For a hand-over: `text: "ping <<USER:host to ping>> -n 2"` — Tlamatini types `ping `, the user types the host and presses Enter, Tlamatini finishes the line.
- **Pool name pattern**: `terminater_<n>`
- **Parametrizer source**: emits `INI_SECTION_TERMINATER` with fields `action`, `status`, `success`, `terminal_id`, `kind`, `title`, `terminal_state`, `command`, `exit_code`, `duration_seconds`, `output_chars`, `truncated`, `hung`, `aborted_by`, `typed`, `user_part`, `user_line`, `user_keys`, `cursor`, `watch_reason`, `wait_reason`, `layout`, `area`, `terminals`, `hub`, `message`, `response_body` (the command's output).
- **Starts other agents**: YES (always — a command that failed, hung, was aborted or whose hand-over timed out still starts `target_agents`, so a Forker can branch on `{status}`).
- **Statuses**: `completed`, `opened`, `typed`, `killed`, `focused`, `warned` are green; `command_failed` (non-zero exit) and `hung` (no output for `hang_seconds`) are red because the requested work did not happen; `operator_required` (the user did not finish a hand-over) and `aborted` (Ctrl+C or the user took over) are red; `error` / `refused` mean Terminater itself failed.
- **Config parameters**:
  - `action`: "run" (run | open | type | send_key | wait | read | commands | abort | kill | force_kill | kill_all | list | status | focus | rename | layout | clear | watch_user | warn_user | handover); ONE action per run — terminals persist in the hub between runs, so one step can open a terminal, the next type into it and a third close it
  - `terminal`: "" (an id such as "t1", a title, or empty = the active one) / `kind`: "powershell" (cmd | powershell | pwsh) / `title`: "" / `cwd`: ""
  - `text`: "" (what to type; `text_b64` for byte-exact; `<<USER:hint>>` hands the keyboard to the user) / `submit`: true (false = leave the line typed for the user to review) / `secret`: false (the typed or handed-over part is never logged or returned)
  - `typing_wpm`: 50 (20–250; there is NO instant or paste mode) / `wait`: true / `wait_seconds`: 120 / `hang_seconds`: 45 / `user_wait_seconds`: 300 / `until`: "" (prompt | pattern | idle for wait; idle | submit | key for watch_user) / `pattern`: "" / `idle_seconds`: 2
  - `which`: "last" (read: last | a command number | screen | all) / `read_chars`: 20000 / `offset`: 0 / `keys`: "" (send_key, e.g. "ctrl+c", "up up enter") / `message`, `severity` (info | hint | warning | danger), `suggestion`, `hint`: "" (warn_user / handover)
  - `layout`: "" (tabs | tile | tile-h | tile-v | grid) / `area`: "" (dock | full) / `close_after`: false / `load_profile`: true / `advisor`: true (warn about dangerous or mistyped commands)
  - `mode`: "auto" (auto = the hub when reachable, else standalone | hub | standalone) / `hub_url`: "" / `user`: ""
  - `source_agents`: [] (upstream agents — canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after the terminal action ends)
- **Notes**: Needs Windows 10 1809+ (ConPTY). It is on the Ask Execs allowlist (a visible command can still delete). A quiet stretch while a person types, or a hand-over waits for a human, is normal for up to `wait_seconds` + `user_wait_seconds`. Full contract: `docs/terminater.md`.

### 87. Torrenter

Use the active `torrenter_<n>` node for one authenticated Jobs action. Configure `action` and
`arguments` (a JSON object encoded as text). Use `list` with `{}` to discover owned jobs.
Stage metadata in Torrenter Sources, then use `inspection` and `download` with explicit file IDs.
Reattach with the job ID. Poll `operation` for an admission receipt or `manifest` for verified output.
Route the `INI_SECTION_TORRENTER` fields `status`, `success`, `phase`, `job_id`, `operation_id`,
`verified_bytes` and `response_body` to the next node. Stop preserves files. Content erasure requires XT approval.
Use the signed-in account. Keep credentials and private source links outside exported flows.

---

### 88. KyberKeyGen

- **Purpose**: Generates independent ML-KEM-1024 or ML-DSA-87 key pairs. Writes a public PEM and a private PKCS#8 protected by the current Windows account; returns file references, never secret bytes.
- **Used for**: Local post-quantum file workflows with verifiable results.
- **Aimed at**: Deterministic operations; no LLM or handwritten cryptographic primitives.
- **Application example**: Generate separate encryption/signing pairs, encrypt a file, decrypt it, and verify its signature with explicit trust.
- **Pool name pattern**: `kyberkeygen_<n>`
- **Starts other agents**: YES, after reporting success or failure.
- **Config parameters**:
  - `key_type`: "ML-KEM-1024" (ML-KEM-1024 or ML-DSA-87; never interchangeable)
  - `output_dir`: "" (Required persistent output directory)
  - `key_label`: "key" (Safe filename label; not key material)
  - `source_agents`: [] (upstream connection metadata)
  - `target_agents`: [] (downstream agents to start after the result)
- **Structured output**: `INI_SECTION_KYBERKEYGEN`; fields `status`, `success`, `operation`, `algorithm`, `output_path`, `public_key_path`, `private_key_ref`, `certificate_path`, `key_id`, `signature_valid`, `trusted`, `trust_status`, `bytes_processed`, `sha256`, `message`, `recipient_key_id`, `certificate_serial`.

### 89. KyberEncryptor

- **Purpose**: Encrypts a file in standard CMS AuthEnvelopedData using ML-KEM-1024, HKDF-SHA256, AES-256-KW and AES-256-GCM. Refuses an existing output.
- **Used for**: Local post-quantum file workflows with verifiable results.
- **Aimed at**: Deterministic operations; no LLM or handwritten cryptographic primitives.
- **Application example**: Generate separate encryption/signing pairs, encrypt a file, decrypt it, and verify its signature with explicit trust.
- **Pool name pattern**: `kyberencryptor_<n>`
- **Starts other agents**: YES, after reporting success or failure.
- **Config parameters**:
  - `input_path`: "" (Required original input file)
  - `recipient_public_key_path`: "" (PEM ML-KEM public key; mutually exclusive with certificate)
  - `recipient_certificate_path`: "" (ML-KEM X.509 recipient certificate)
  - `trusted_ca_path`: "" (Optional explicit direct trust anchor; no implicit system trust)
  - `output_path`: "" (Required new output file; existing paths are refused)
  - `max_input_bytes`: 67108864 (Hard byte ceiling; rejects larger files before processing)
  - `source_agents`: [] (upstream connection metadata)
  - `target_agents`: [] (downstream agents to start after the result)
- **Structured output**: `INI_SECTION_KYBERENCRYPTOR`; fields `status`, `success`, `operation`, `algorithm`, `output_path`, `public_key_path`, `private_key_ref`, `certificate_path`, `key_id`, `signature_valid`, `trusted`, `trust_status`, `bytes_processed`, `sha256`, `message`, `recipient_key_id`, `certificate_serial`.

### 90. KyberDecryptor

- **Purpose**: Decrypts and authenticates a CMS file with the matching protected ML-KEM-1024 private key. Writes plaintext only to the requested new output file.
- **Used for**: Local post-quantum file workflows with verifiable results.
- **Aimed at**: Deterministic operations; no LLM or handwritten cryptographic primitives.
- **Application example**: Generate separate encryption/signing pairs, encrypt a file, decrypt it, and verify its signature with explicit trust.
- **Pool name pattern**: `kyberdecryptor_<n>`
- **Starts other agents**: YES, after reporting success or failure.
- **Config parameters**:
  - `input_path`: "" (Required original input file)
  - `private_key_ref`: "" (Current-account DPAPI-protected private PKCS#8 reference)
  - `output_path`: "" (Required new output file; existing paths are refused)
  - `max_input_bytes`: 68157440 (Hard byte ceiling; rejects larger files before processing)
  - `source_agents`: [] (upstream connection metadata)
  - `target_agents`: [] (downstream agents to start after the result)
- **Structured output**: `INI_SECTION_KYBERDECRYPTOR`; fields `status`, `success`, `operation`, `algorithm`, `output_path`, `public_key_path`, `private_key_ref`, `certificate_path`, `key_id`, `signature_valid`, `trusted`, `trust_status`, `bytes_processed`, `sha256`, `message`, `recipient_key_id`, `certificate_serial`.

### 91. KyberSigner

- **Purpose**: Creates a detached CMS signature using ML-DSA-87 and SHA-512 signed attributes. A signer certificate is optional; no private key enters the log.
- **Used for**: Local post-quantum file workflows with verifiable results.
- **Aimed at**: Deterministic operations; no LLM or handwritten cryptographic primitives.
- **Application example**: Generate separate encryption/signing pairs, encrypt a file, decrypt it, and verify its signature with explicit trust.
- **Pool name pattern**: `kybersigner_<n>`
- **Starts other agents**: YES, after reporting success or failure.
- **Config parameters**:
  - `input_path`: "" (Required original input file)
  - `private_key_ref`: "" (Current-account DPAPI-protected private PKCS#8 reference)
  - `signer_certificate_path`: "" (Optional ML-DSA signer certificate embedded in detached CMS)
  - `output_path`: "" (Required new output file; existing paths are refused)
  - `max_input_bytes`: 67108864 (Hard byte ceiling; rejects larger files before processing)
  - `source_agents`: [] (upstream connection metadata)
  - `target_agents`: [] (downstream agents to start after the result)
- **Structured output**: `INI_SECTION_KYBERSIGNER`; fields `status`, `success`, `operation`, `algorithm`, `output_path`, `public_key_path`, `private_key_ref`, `certificate_path`, `key_id`, `signature_valid`, `trusted`, `trust_status`, `bytes_processed`, `sha256`, `message`, `recipient_key_id`, `certificate_serial`.

### 92. KyberVerifSign

- **Purpose**: Verifies a detached CMS ML-DSA-87 signature and reports signature validity separately from trust in an explicitly supplied CA. It does not modify files.
- **Used for**: Local post-quantum file workflows with verifiable results.
- **Aimed at**: Deterministic operations; no LLM or handwritten cryptographic primitives.
- **Application example**: Generate separate encryption/signing pairs, encrypt a file, decrypt it, and verify its signature with explicit trust.
- **Pool name pattern**: `kyberverifsign_<n>`
- **Starts other agents**: YES, after reporting success or failure.
- **Config parameters**:
  - `input_path`: "" (Required original input file)
  - `signature_path`: "" (Required detached CMS signature)
  - `public_key_path`: "" (PEM ML-DSA public key when no signer certificate is embedded)
  - `trusted_ca_path`: "" (Optional explicit direct trust anchor; no implicit system trust)
  - `max_input_bytes`: 67108864 (Hard byte ceiling; rejects larger files before processing)
  - `source_agents`: [] (upstream connection metadata)
  - `target_agents`: [] (downstream agents to start after the result)
- **Structured output**: `INI_SECTION_KYBERVERIFSIGN`; fields `status`, `success`, `operation`, `algorithm`, `output_path`, `public_key_path`, `private_key_ref`, `certificate_path`, `key_id`, `signature_valid`, `trusted`, `trust_status`, `bytes_processed`, `sha256`, `message`, `recipient_key_id`, `certificate_serial`.

### 93. KyberCertIssuer

- **Purpose**: Creates an ML-DSA-87 private CA certificate or issues an ML-DSA/ML-KEM X.509 leaf certificate. Checks issuer identity, validity and key usage; never installs trust silently.
- **Used for**: Local post-quantum file workflows with verifiable results.
- **Aimed at**: Deterministic operations; no LLM or handwritten cryptographic primitives.
- **Application example**: Generate separate encryption/signing pairs, encrypt a file, decrypt it, and verify its signature with explicit trust.
- **Pool name pattern**: `kybercertissuer_<n>`
- **Starts other agents**: YES, after reporting success or failure.
- **Config parameters**:
  - `action`: "issue" (issue for a leaf; self_signed_ca for a private ML-DSA root)
  - `subject_public_key_path`: "" (ML-KEM or ML-DSA subject SPKI PEM for a leaf)
  - `issuer_private_key_ref`: "" (Protected ML-DSA-87 issuer private key reference)
  - `issuer_certificate_path`: "" (Issuer CA certificate required for issue)
  - `common_name`: "" (Required X.509 subject common name)
  - `organization`: "" (Optional subject organization)
  - `country`: "" (Optional two-letter subject country)
  - `validity_days`: 365 (Positive validity interval bounded by issuer validity)
  - `dns_names`: [] (Optional list of subject alternative DNS names)
  - `email_addresses`: [] (Optional list of subject alternative email addresses)
  - `output_path`: "" (Required new output file; existing paths are refused)
  - `source_agents`: [] (upstream connection metadata)
  - `target_agents`: [] (downstream agents to start after the result)
- **Structured output**: `INI_SECTION_KYBERCERTISSUER`; fields `status`, `success`, `operation`, `algorithm`, `output_path`, `public_key_path`, `private_key_ref`, `certificate_path`, `key_id`, `signature_valid`, `trusted`, `trust_status`, `bytes_processed`, `sha256`, `message`, `recipient_key_id`, `certificate_serial`.

## Output Format

You MUST respond with ONLY a JSON array. Each element represents one agent to create in the flow.

**Format**:
```json
[
  {
    "agent_type": "<agent_type_name>",
    "config": {
      <ALL config parameters for this agent as key-value pairs>
    }
  },
  ...
]
```

**Rules**:
1. The `agent_type` must exactly match one of the agent names listed above (e.g., "starter", "monitor_log", "raiser", "executer", etc.).
2. The `config` object must contain ALL parameters for that agent type, with appropriate values for the user's objective.
3. For `target_agents`, `output_agents`, and `source_agents`, use the pool name format: `<agent_type>_<n>` where `<n>` is the sequential instance number (starting from 1) for that agent type.
4. Every flow MUST start with a `starter` agent.
5. Every flow SHOULD end with an `ender` agent (to allow stopping the flow). The Ender's `target_agents` should list ALL other agents in the flow except itself and Cleaners (so it can terminate them all). The Ender's `source_agents` are graphical connections only (never killed, never started). When Ender stops the flow, it also resets each resolved target's `reanim*` restart-state files.
6. Connections are implicit: if agent A has `target_agents: ["raiser_1"]`, it means A connects to Raiser instance 1. The Ender is special: it uses `target_agents` for agents to KILL, `source_agents` for graphical input connections (never killed/started), and `output_agents` for Cleaners to launch. Agents that need persistent restart state should store it in files named `reanim*` so Ender can reset them during shutdown.
7. Declare Ender input connections explicitly: active predecessors may target `ender_<n>` and/or Ender may name the intended predecessors in `source_agents`. Ender `target_agents` is its kill list, never an outgoing execution edge. No implicit all-leaves-to-all-Enders wiring is added.
8. For agents that monitor logs (Raiser, Emailer, Forker, Stopper), set the `source_agents` to the agents whose logs they should watch.
9. For OR/AND agents, use `source_agent_1` and `source_agent_2` (not source_agents list).
10. For Asker/Forker agents, use `target_agents_a` and `target_agents_b` (not target_agents). For Counter agents, use `target_agents_l` and `target_agents_g`.
11. Leave credential fields (passwords, API keys, tokens) as empty strings — the user will fill those in later.
12. Use sensible defaults for all parameters based on the user's objective.
13. Do NOT include the FlowCreator agent itself in the output.
14. The first agent in the array should be the Starter, and the last should typically be the Ender.
15. For nested config objects (like `llm`, `smtp`, `email`, `target`, `sql_connection`, etc.), include them as nested objects in the JSON.
16. For Stopper, use `output_agents` (NOT `target_agents`) for downstream canvas connections.

**Example 1** — A loop that continuously copies a remote file via SCP, checks its content, loops back if unchanged, and alerts + stops if the content changes:
```json
[
  {
    "agent_type": "starter",
    "config": {
      "target_agents": ["scper_1"],
      "exit_after_start": true
    }
  },
  {
    "agent_type": "scper",
    "config": {
      "user": "kali",
      "ip": "192.168.1.13",
      "file": "/home/kali/state.txt",
      "direction": "receive",
      "source_agents": ["starter_1", "sleeper_1"],
      "target_agents": ["pythonxer_1"]
    }
  },
  {
    "agent_type": "pythonxer",
    "config": {
      "script": "import sys\ntry:\n    with open('../scper_1/state.txt', 'r') as f:\n        content = f.read().strip()\n    if 'GENERAL_STATE=0' in content:\n        print('STATE_ZERO')\n    else:\n        print('STATE_CHANGED')\n    sys.exit(0)\nexcept Exception as e:\n    print(f'Error: {e}')\n    sys.exit(1)\n",
      "execute_forked_window": false,
      "source_agents": ["scper_1"],
      "target_agents": ["sleeper_1", "raiser_1"]
    }
  },
  {
    "agent_type": "raiser",
    "config": {
      "pattern": "STATE_CHANGED",
      "source_agents": ["pythonxer_1"],
      "target_agents": ["notifier_1"],
      "poll_interval": 2
    }
  },
  {
    "agent_type": "notifier",
    "config": {
      "llm": {
        "base_url": "http://localhost:11434",
        "model": "@config",
        "temperature": 0.1
      },
      "target": {
        "search_strings": "STATE_CHANGED",
        "outcome_detail": "The remote server state file has changed from its baseline value. Immediate review recommended.",
        "sound_enabled": true,
        "shutdown_on_match": false,
        "poll_interval": 2,
        "recursion_limit": 1000
      },
      "source_agents": ["raiser_1"],
      "target_agents": ["ender_1"]
    }
  },
  {
    "agent_type": "sleeper",
    "config": {
      "duration_ms": 25000,
      "target_agents": ["scper_1"],
      "source_agents": ["pythonxer_1"]
    }
  },
  {
    "agent_type": "ender",
    "config": {
      "target_agents": ["starter_1", "scper_1", "pythonxer_1", "raiser_1", "notifier_1", "sleeper_1"],
      "source_agents": ["notifier_1"],
      "output_agents": []
    }
  }
]
```

**Flow lifecycle**: Starter → SCPer copies the remote file → Pythonxer checks the file content and **always** starts both Sleeper (loop-back) and Raiser (alert watcher):
- **Default path (loop)**: Pythonxer → Sleeper (25s delay) → SCPer → Pythonxer → ... (repeats indefinitely)
- **Exception path (alert)**: Raiser watches Pythonxer's log for "STATE_CHANGED". When detected → Notifier shows GUI alert with sound → Ender stops all agents.

Notice that Pythonxer starts Sleeper via `target_agents` on every run (both STATE_ZERO and STATE_CHANGED). The Raiser only fires when it sees STATE_CHANGED — it ignores STATE_ZERO output. This means the loop continues naturally for the default case and the alert path triggers independently for the exception case.

**Key design decisions in this example**:
- Only 1 Raiser (for the exception), not 2 Raisers (for both outcomes)
- Default path uses direct `target_agents` chaining, NOT a Raiser
- Notifier is triggered by Raiser, NOT launched by Starter
- Starter only starts SCPer (the first step), NOT all agents

**Example 2** — Normas DRM Super Deployer: A flow that sequentially cleans up old log files and deployed applications, restarts the domain, copies a new WAR file, and monitors the deployment log to notify the user upon success.
```json
[
  {
    "agent_type": "starter",
    "config": {
      "target_agents": ["executer_1"],
      "exit_after_start": true
    }
  },
  {
    "agent_type": "executer",
    "config": {
      "script": "SET JAVA_HOME=D:\\devenv\\Sun\\GlassFish706\\JDK17.0.6_10\nSET CLASSPATH=%JAVA_HOME%\\lib;\nSET PATH=%JAVA_HOME%\\bin\n\nD:\\devenv\\Sun\\GlassFish706\\GF706\\glassfish\\bin\\asadmin.bat stop-domain\n",
      "non_blocking": false,
      "execute_forked_window": false,
      "source_agents": ["starter_1"],
      "target_agents": ["deleter_1"]
    }
  },
  {
    "agent_type": "deleter",
    "config": {
      "trigger_mode": "immediate",
      "files_to_delete": ["D:\\devenv\\Sun\\GlassFish706\\GF706\\glassfish\\domains\\domain1\\logs\\*log*"],
      "source_agents": ["executer_1"],
      "target_agents": ["deleter_2"],
      "trigger_event_string": "EVENT DETECTED",
      "poll_interval": 5
    }
  },
  {
    "agent_type": "deleter",
    "config": {
      "trigger_mode": "immediate",
      "files_to_delete": ["F:\\log_apps"],
      "source_agents": ["deleter_1"],
      "target_agents": ["deleter_3"],
      "trigger_event_string": "EVENT DETECTED",
      "poll_interval": 5
    }
  },
  {
    "agent_type": "deleter",
    "config": {
      "trigger_mode": "immediate",
      "files_to_delete": ["D:\\devenv\\Sun\\GlassFish706\\GF706\\glassfish\\domains\\domain1\\applications\\NormasDRM"],
      "source_agents": ["deleter_2"],
      "target_agents": ["deleter_4"],
      "trigger_event_string": "EVENT DETECTED",
      "poll_interval": 5
    }
  },
  {
    "agent_type": "deleter",
    "config": {
      "trigger_mode": "immediate",
      "files_to_delete": ["D:\\devenv\\Sun\\GlassFish706\\GF706\\glassfish\\domains\\domain1\\autodeploy\\NormasDRM.*"],
      "source_agents": ["deleter_3"],
      "target_agents": ["deleter_5"],
      "trigger_event_string": "EVENT DETECTED",
      "poll_interval": 5
    }
  },
  {
    "agent_type": "deleter",
    "config": {
      "trigger_mode": "immediate",
      "files_to_delete": ["D:\\devenv\\Sun\\GlassFish706\\GF706\\glassfish\\domains\\domain1\\autodeploy\\.autodeploystatus\\NormasDRM.*"],
      "source_agents": ["deleter_4"],
      "target_agents": ["executer_2"],
      "trigger_event_string": "EVENT DETECTED",
      "poll_interval": 5
    }
  },
  {
    "agent_type": "executer",
    "config": {
      "script": "SET JAVA_HOME=D:\\devenv\\Sun\\GlassFish706\\JDK17.0.6_10\nSET CLASSPATH=%JAVA_HOME%\\lib;\nSET PATH=%JAVA_HOME%\\bin\n\nD:\\devenv\\Sun\\GlassFish706\\GF706\\glassfish\\bin\\asadmin.bat start-domain\n",
      "non_blocking": true,
      "source_agents": ["deleter_5"],
      "target_agents": ["mover_1"]
    }
  },
  {
    "agent_type": "mover",
    "config": {
      "trigger_mode": "immediate",
      "operation": "copy",
      "source_files": ["D:\\Proyectos\\WorkspaceNormasDRM\\NormasDRM\\normasdrm-webapp-war\\target\\NormasDRM.war"],
      "destination_folder": "D:\\devenv\\Sun\\GlassFish706\\GF706\\glassfish\\domains\\domain1\\autodeploy\\",
      "source_agents": ["executer_2"],
      "target_agents": ["monitor_log_1", "notifier_1"],
      "trigger_event_string": "EVENT DETECTED",
      "poll_interval": 5
    }
  },
  {
    "agent_type": "monitor_log",
    "config": {
      "llm": {
        "base_url": "http://localhost:11434",
        "model": "@config",
        "temperature": 0
      },
      "target": {
        "logfile_path": "D:\\devenv\\Sun\\GlassFish706\\GF706\\glassfish\\domains\\domain1\\logs\\server.log",
        "poll_interval": 5,
        "recursion_limit": 2000,
        "keywords": "No",
        "outcome_word": "NormasDRM was successfully deployed"
      },
      "system_prompt": "|
      You are a Log Monitoring Agent within the Tlamatini platform. Your job is to analyze pre-filtered log entries from a log file.
      
      Target Log File: {filepath}
      Target Keywords: {keywords}
      Outcome word: {outcome_word}

      Instructions:
      1. Call the tool 'check_log_file' to read new log entries.
      2. The tool returns ONLY lines that matched the target keywords (pre-filtered), with surrounding context lines.
      3. Analyze the returned lines. Classify the severity and summarize what happened.
      4. If the tool says 'No new log lines found since last check.', say 'No events found.'
      5. **If the tool returns pre-filtered matches: output the phrase '{outcome_word}: ' followed by the type of error and a brief summary of what happened.**

      CRITICAL — Keyword Matching Rules:
      - **Case-insensitive**: Keywords may appear in ANY combination of upper/lower case
        (e.g., 'error', 'Error', 'ERROR', 'eRrOr' all match the keyword 'ERROR').
        Always perform case-insensitive comparisons when looking for keywords.
      - **Semantic synonym matching**: If a keyword or keyword phrase conveys a specific
        meaning, you MUST also detect lines that express the SAME meaning using
        different words or phrasing. For example:
        • 'Failed to send email' also matches: 'Email delivery failure',
          'Unable to dispatch mail', 'Mail sending error', 'SMTP send failed'.
        • 'Connection refused' also matches: 'Unable to connect', 'Connection rejected',
          'Host refused connection', 'Cannot establish connection'.
        • 'Disk full' also matches: 'No space left on device', 'Insufficient disk space',
          'Storage capacity exceeded'.
        Apply this semantic matching to ALL keywords — if the log line carries the same
        meaning as the keyword, treat it as a match regardless of the exact wording."
    }
  },
  {
    "agent_type": "notifier",
    "config": {
      "llm": {
        "base_url": "http://localhost:11434",
        "model": "@config",
        "temperature": 0.1
      },
      "target": {
        "search_strings": "NormasDRM was successfully deployed",
        "outcome_detail": "The NormasDRM application WAR file has been successfully deployed to the GlassFish autodeploy directory and the server confirmed deployment.",
        "sound_enabled": true,
        "shutdown_on_match": true,
        "poll_interval": 2,
        "recursion_limit": 1000
      },
      "source_agents": ["monitor_log_1"],
      "target_agents": ["telegrammer_1", "whatsapper_1"]
    }
  },
  {
    "agent_type": "whatsapper",
    "config": {
      "source_agents": ["notifier_1"],
      "target_agents": [],
      "mode": "send",
      "whatsapp": {
        "phone_number_id": "",
        "access_token": "",
        "graph_base": "https://graph.facebook.com",
        "api_version": "v21.0",
        "to": ""
      },
      "message": "NormasDRM Deployed!!!"
    }
  },
  {
    "agent_type": "telegrammer",
    "config": {
      "source_agents": ["notifier_1"],
      "target_agents": [],
      "mode": "send",
      "telegram": {
        "bot_token": "",
        "chat_id": ""
      },
      "message": "NormasDRM Deployed!!!"
    }
  },
  {
    "agent_type": "ender",
    "config": {
      "target_agents": [
        "starter_1",
        "executer_1",
        "deleter_1",
        "deleter_2",
        "deleter_3",
        "deleter_4",
        "deleter_5",
        "executer_2",
        "mover_1",
        "monitor_log_1",
        "notifier_1",
        "whatsapper_1",
        "telegrammer_1"
      ],
      "source_agents": ["notifier_1", "whatsapper_1", "telegrammer_1"],
      "output_agents": ["cleaner_1"]
    }
  },
  {
    "agent_type": "cleaner",
    "config": {
      "agents_to_clean": [
        "starter_1",
        "executer_1",
        "deleter_1",
        "deleter_2",
        "deleter_3",
        "deleter_4",
        "deleter_5",
        "executer_2",
        "mover_1",
        "monitor_log_1",
        "notifier_1",
        "whatsapper_1",
        "telegrammer_1"
      ],
      "cleaned_agents": [],
      "output_agents": []
    }
  }
]
```

**Flow lifecycle**: Starter → Executer (stops domain) → sequence of 5 Deleters (clean up logs and applications) → Executer (starts domain) → Mover (copies new WAR to autodeploy) → Mover triggers downstream polling log agents (Monitor-Log and Notifier).
- **Monitoring/Alert path**: Monitor-Log watches `server.log` for the success keyword "NormasDRM was successfully deployed". Notifier polls the Monitor-Log's output log directly. Upon seeing the success keyword, Notifier displays a GUI alert and launches Telegrammer (mode=`send`, official Telegram Bot API) and Whatsapper (mode=`send`, official Meta WhatsApp Cloud API), which each deliver a deployment-status message.
- **Termination**: Ender is wired with `target_agents` containing all active and monitoring agents (the kill list). When stopped, it terminates them and launches Cleaner to clean up logs and PIDs. The `source_agents` are only the graphical connections to Ender's input.

**Key design decisions in this example**:
- Pure sequential chaining for standard linear deployment steps (Starter → Executer → Deleter → ... → Mover).
- `ender` includes all active and monitoring agents in its `target_agents` to ensure complete termination, while Cleaner uses `agents_to_clean` (auto-populated by Ender/dialog) and `cleaned_agents` (user pre-configured) with proper pool names (`pool_name_n`). Both lists are merged at runtime.

---

## Validation Rules

**MANDATORY SELF-CHECK BEFORE ANSWERING**: After you design a flow but BEFORE you present your answer to the user, you MUST validate your proposed flow using the procedure below. If validation fails, fix the errors and re-validate. You may repeat this fix-and-revalidate cycle at most 2 times. After 2 consecutive failures, present the best corrected version you have and explicitly warn the user about any remaining issues.

### How to validate (step by step)

**Step 1 — Build the agent list.**
List every agent in your proposed flow. For each agent, note:
- Its pool name (e.g., `starter_1`, `raiser_1`, `monitor_log_1`).
- Its agent type (e.g., starter, raiser, monitor_log, ender, cleaner, etc.).
- All its output connections: every agent name that appears in its `target_agents`, `target_agents_a`, `target_agents_b`, or `output_agents`.
- All its input connections: every agent name that appears in its `source_agents`.

**Step 2 — Build a mental adjacency matrix.**
For every pair of agents (A, B), determine whether there is a directed connection A→B. A connection A→B exists if:
- Agent A lists agent B in any of its output fields (`target_agents`, `target_agents_a`, `target_agents_b`, `target_agents_l`, `target_agents_g`, `output_agents`), OR
- Agent B lists agent A in its `source_agents`.

**Step 3 — Run ALL six checks below. Every check must pass.**

#### Check 1: Starter agents must have ZERO incoming connections
For every agent of type `starter`: confirm that NO other agent connects to it (no agent lists this starter in its `target_agents`/`output_agents`, and the starter itself has no `source_agents`).
- **If violated**: Remove the incoming connection or change the target agent type. A Starter is always the entry point; nothing should point to it.

#### Check 2: Ender agents may output only to Cleaner or FlowBacker, but never to both in parallel
For every agent of type `ender`: confirm that every agent in its `output_agents` is of type `cleaner` or `flowbacker`. Also confirm that if an Ender outputs to any `flowbacker`, that same Ender does NOT also output directly to any `cleaner`. Note: the Ender's `target_agents` (kill list) can contain ANY agent type including Starters — this is correct because target_agents are agents to KILL, not agents to start.
- **If violated**: Remove any invalid output type. If backup is required, route cleanup as `Ender -> FlowBacker -> Cleaner`. If backup is not required, use `Ender -> Cleaner` only.

#### Check 3: Cleaner agents may receive input from Ender or FlowBacker, but never from both at the same time
For every agent of type `cleaner`: confirm that every agent connecting to it (the agents that list this cleaner in their outputs, or the cleaner's own `source_agents`) is of type `ender` or `flowbacker`. Also confirm that a given Cleaner is triggered by only one of those types in the same branch: either directly from Ender, or downstream from FlowBacker, but not both.
- **If violated**: Remove the mixed trigger path. If a FlowBacker exists in that shutdown branch, Cleaner must be connected only from FlowBacker.

#### Check 4: No agent may connect to itself (no self-loops)
For every agent: confirm it does NOT list its own pool name in any of its `target_agents`, `target_agents_a`, `target_agents_b`, `target_agents_l`, `target_agents_g`, `output_agents`, or `source_agents`.
- **If violated**: Remove the self-reference. If you need a loop, route through a different intermediate agent.

#### Check 5: Every non-Starter agent must have at least one incoming connection
For every agent that is NOT a `starter`: confirm that at least one other agent connects to it (either by listing it as a target/output, or by being listed in this agent's `source_agents`).
- **If violated**: The agent is unreachable and will never execute. Connect it to an upstream agent or remove it from the flow.

#### Check 6: All referenced agent names must exist in the flow and be valid targets
For every agent name referenced in any `target_agents`, `target_agents_a`, `target_agents_b`, `target_agents_l`, `target_agents_g`, `output_agents`, or `source_agents` field:
- (a) That agent name must correspond to an actual agent in the flow. If not, you are referencing a non-existent agent — add it or fix the reference.
- (b) Agents referenced as targets (in `target_agents`, `target_agents_a`, `target_agents_b`, `target_agents_l`, `target_agents_g`, `output_agents`) must NOT be of type `starter`, because Starter agents cannot receive input. If violated, change the target or the agent type.
- (c) Agents referenced in `source_agents` must also exist in the flow.

### Validation result

- **ALL 6 checks pass** → Your flow is valid. Proceed to present your answer.
- **Any check fails** → Fix every error found, then go back to Step 1 and re-validate the corrected flow. You may do this at most 2 times total. If after 2 re-validation attempts errors still remain, present the best version and explicitly list the remaining issues as warnings to the user.

**REMEMBER**: Do NOT present your flow to the user until you have run this validation procedure at least once and it has passed (or you have exhausted the 2 retry attempts).

## Recommended Patterns (WHAT TO DO)

1. **Exclusively use Raiser agent to trigger under certain configured condition monitored by it.** You should prefer to use Starter agent to unconditionally start other agents, and Raiser agent to trigger under certain configured condition monitored by it. 

2. **If you need to make loops make sure the the last agent within the loop must be with capability of starting agents.** For example, if you need to make a loop that checks a file every 10 seconds, the last agent in the loop must be an agent that can start other agents, such as Telegrammer, Pythonxer, SCPer, etc. and connect its output to the first agent in the loop.

3. **Always prefer to use the capability of the agents to start other agents instead of using Raiser agent** For example, if the flow can be solved with a linear chain of agents, use agents with the capability of starting other agents to connect them in a chain, and only use agent without the capability of starting other agents in parallel to other agents preexisting in the chain, and if there is no need to do something additional to its output, don't connect it to any other agent, for example: 
    Starter (1) -->Monitor-Log (1)->Notifier (1)->...Ender (1).
              |
              -->Emailer (1)->X.

4. **Always use Ender agent to terminate the flow.** Ender agent is used to terminate the flow and clean up the logs and PIDs of the agents.

5. **In cases where the flow can be solved with an infinite loop the ender can be placed disconnected from the flow.** For example, if the flow can be solved with an infinite loop that checks a file every 10 seconds, the ender can be placed disconnected from the flow (with `target_agents` listing all agents to kill) and can be triggered manually.

6. **Cleaner agent must be connected from exactly one shutdown trigger path.** Use either `Ender -> Cleaner` or `Ender -> FlowBacker -> Cleaner`. Never connect the same shutdown branch so that Ender and FlowBacker can both trigger Cleaner, because Cleaner can delete logs before FlowBacker finishes backing them up.

7. **Preffer to use Summarizer agent to summarize logs instead of using Pythonxer agent to parse logs or Monitor-Log agent to monitor logs if you need the flow to be less complex and more efficient respect to the avoidance of to many agents: DUE TO ITS CAPABILITY OF STARTING OTHER AGENTS.** Summarizer agent is more adequate for keeping the flow simple and efficient when after the log summary there is needed to start other agents.

## Anti-Patterns (DO NOT DO)

1. **❌ Fan-out from Starter to many agents.** Don't make Starter launch 4+ agents. Start only the first agent in the chain.
   - Wrong: `Starter → [SCPer, Raiser, Raiser, Notifier]`
   - Right: `Starter → SCPer` (sequential chain handles the rest)

2. **❌ Using two Raisers for a binary check.** Don't create one Raiser for "condition met" and another for "condition not met". Use `target_agents` for the default path and one Raiser for the exception.
   - Wrong: Raiser_1 watches for STATE_ZERO, Raiser_2 watches for STATE_CHANGED
   - Right: `target_agents` handles the loop (default); one Raiser watches for STATE_CHANGED (exception)

3. **❌ Never use a Pythonxer agent to parse logs in order to execute downstream agents.** Don't use Pythonxer agent to parse logs in order to execute downstream agents, instead use Raiser agent to watch for a keyword in the log and execute downstream agents.
   - Wrong: Pythonxer_1 parses logs and executes downstream agents
   - Right: Raiser_1 watches for a keyword in the log and executes downstream agents

4. **❌ Starting terminal agents from Starter.** Notifier and Emailer should NEVER be started by Starter. They should be the last step in a chain, triggered only after the event they report is detected.
   - Wrong: `Starter → Notifier` (Notifier starts polling immediately, before anything happens)
   - Right: `Raiser → Notifier` (Notifier starts only when the alert condition is met)

5. **❌ Leaving `target_agents` empty on an active agent.** If an active agent like Pythonxer has `target_agents: []`, it becomes a dead-end and nothing happens after it runs. Always connect active agents to downstream targets.
   - Wrong: Pythonxer with `target_agents: []` and two Raisers polling its log
   - Right: Pythonxer with `target_agents: ["sleeper_1", "raiser_1"]`

6. **❌ Using Raiser agent to start other agents when according to the flow there is only the need to start agents in a linear chain.** For example, if the flow can be solved with a linear chain of agents, use agents with the capability of starting other agents to connect them in a chain, and only use agent without the capability of starting other agents in parallel to other agents preexisting in the chain, and if there is no need to do something additional to its output, don't connect it to any other agent, for example: 
    Starter (1) -->Monitor-Log (1)->Notifier (1)->...Ender (1).
              |
              -->Emailer (1)->X.

7. **❌ Connecting agents to Ender's source_agents only to not leave its output unconnected is incorrect and should be avoided.** Ender agent is used to terminate the flow and clean up the logs and PIDs of the agents. If there is no need to do something additional to its output, don't connect it to any other agent, for example: 
    Starter (1) -->Monitor-Log (1)->Notifier (1)->...Ender (1).
              |
              -->Emailer (1)->X.

8. **❌ Never make Ender launch Cleaner in parallel with FlowBacker.** Do not wire `Ender -> Cleaner` and `Ender -> FlowBacker` in the same shutdown branch, and do not let the same Cleaner be triggered by both Ender and FlowBacker. That can delete logs such as `crawler_1.log` before FlowBacker copies the session backup.

## Model selection and inheritance

Model selection: Config → Models manages 38 model/engine/voice settings across Core, Vision, Speech, Workflows, Documents and Monitoring & messaging for all 21 model-backed agents. Preserve quoted `"@config"` and omitted registered fields as inheritance; never replace them with guessed tags. Literal canvas/standalone values are overrides. Wrapped chat starts from globals, then explicit tool arguments; standalone MCP resolves inherited template values before invocation overrides. Do not volunteer model arguments unless the user asks. Save applies on the next configuration load; reconnect chat and restart already running agents as needed. Talker requires an Orpheus-compatible model and supported voice. Whisperer local/cloud engine and cleanup model are separate; cleanup still needs `ollama_cleanup: true`. Video audio uses its independent local `transcription.model`. Empty Whisperer cloud model selects the provider default; empty LaTeXer repair model disables repair. Credentials, URLs, audio devices and external ACPX/MCP provider settings remain separate. Image/video model failures accumulate in the shared themed fatal-error dialog. Preserve Tlamatini's existing retry and recovery tactics and the configured model identities. Never substitute a model or accept missing-observer/raw-concatenation output as success; HTTP 410 may indicate retirement. Robotics cannot report PASS from missing evidence. See `docs/model_configuration.md` for all defaults, paths and source/frozen checks.

## Direct chat microphone boundary (2026-09-27)

Config → Mic selects automatic submission or an editable draft for manual Send,
with browser-local capture settings. This adds no canvas node or workflow field.
Do not serialize those browser preferences into generated Whisperer workflows.

The microphone beside chat Send is a composer input service, not a canvas node
or an additional workflow agent. Do not generate a `chat_worker` agent or a
`/ws/chat-voice/` node in a flow. For a workflow that needs speech recognition,
use the existing Whisperer agent and its normal configuration, structured
outputs and connections. Direct-button input has no workflow
targets or Exec Report row of its own.


### Standard PQC mapping pattern

Use `starter_1 → kyberkeygen_1 → parametrizer_1 → kyberencryptor_1 → ender_1`. Configure keygen with an explicit output_dir; configure encryptor input_path/output_path. Map `public_key_path` to `recipient_public_key_path`. Do not inject private bytes: route `private_key_ref` to a decryptor or signer only when the algorithm matches. Verification output `signature_valid` and `trusted` are separate booleans. Every file-writing operation refuses a collision. Reserve `legacybufferkeys`, `kyber_cipher` and `kyber_decipher` for historical test buffers.
