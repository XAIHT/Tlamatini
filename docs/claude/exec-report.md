<!--
═══════════════════════════════════════════════════════════════════
  ✦  T L A M A T I N I  ✦   —   "one who knows"
  Created by  Angela López Mendoza   ·   @angelahack1
  Developer · Architect · Creator of Tlamatini
  Tlamatini Author Banner — do not remove (Angela's name is kept in every build)
═══════════════════════════════════════════════════════════════════
-->
# Tlamatini — Exec Report (Per-Agent Execution Tables on the Final Answer)

> Latest released version: **[v2.5.1](../changes/2026-12-31-v2.5.1.md)**.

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


> **HEADLESS IS FORBIDDEN. ALL EXECUTION MUST BE VISIBLE.** Every automated test, command, diagnostic, script, build, agent, prompt and browser must run in a visible, forked foreground window on Angela's real desktop. Use visible CMD/PowerShell consoles and headed browsers (`headless=False`); keep output on screen and monitor live. No hidden/background execution, including CI or quick checks. If visibility cannot be confirmed, do not run. Mandatory policy: [visible execution](../../TestsVisiblesAndVisibleExecutionFromClaude2Codex.md).

> **Developer/product boundary (Angela, 2026-09-27):** these visibility requirements govern development and verification. They must not create extra windows, steal focus or expose internal diagnostics in the shipped UX. Direct chat dictation keeps status in chat and uses only Tlamatini's main console/log.

When the **"Exec Report"** toolbar checkbox is ticked alongside Multi-Turn, the final answer gets a sequence of HTML tables appended to it — one table per kind of state-changing agent that actually fired, each row = one real tool call + SUCCESS/FAILURE verdict. It is the ground-truth "show-your-work" counterpart to the LLM's prose summary. *(This per-tool SUCCESS/FAILURE verdict is unrelated to — and outlived — the removed whole-answer classifier; see `docs/claude/multi-turn.md`.)*

**Checkbox gating (2026-07-06):** Exec report is a Multi-Turn modifier, so its checkbox is **enabled only while Multi-Turn is checked** — `syncExecReportAvailability()` in `agent_page_state.js` disables + greys it otherwise (mirroring Ask Execs), wired on load, on every Multi-Turn `change`, and on the Step-by-Step force-enable in `agent_page_init.js`. `isExecReportEnabled()` already returns `false` when Multi-Turn is off, so the backend never captures/renders; the gating just makes the dependency obvious in the UI.

## Direct dictation is input, not a wrapped tool invocation

The microphone beside Send uses `/ws/chat-voice/` and the resident
`chat_worker.py`. It returns words to the composer, without calling
`chat_agent_whisperer`, creating a workflow pool or emitting an
`INI_SECTION_WHISPERER` result. It therefore has no standalone Whisperer row
in the Exec Report. Config → Mic may keep recognition in an editable draft;
that mode starts no tool calls before manual Send. After automatic or manual
submission, actual tool calls are captured
according to the existing Multi-Turn/Exec Report settings.

A model-invoked `chat_agent_whisperer` call (a request asking Tlamatini to listen)
remains a wrapped tool and is captured normally. Do not conflate the
two entry points when interpreting a report. [Voice contract](../chat-microphone-design.md).

## Scope — what gets captured

`_resolve_exec_report_spec()` in `agent/mcp_agent.py` checks the curated map first and then the wrapped agent registry. The excerpt below shows selected overrides.

The six [post-quantum agents](../post-quantum-agents.md) use the registry fallback, including read-only KyberVerifSign. The key `kyberkeygen` belongs to `chat_agent_kyberkeygen`. The legacy tool `chat_agent_legacybufferkeys` uses `legacybufferkeys` to keep the two tables separate. Check `success`, `signature_valid` and `trusted` in the verification result. A completed diagnostic alone does not establish a valid signature or a trusted certificate.

```python
_EXEC_REPORT_TOOLS: Dict[str, Tuple[str, str]] = {
    # (tool_name): (agent_key, agent_display)
    "execute_command":         ("executer",       "Executer"),
    "execute_file":            ("pythonxer",      "Pythonxer"),
    "unzip_file":              ("unzip",          "Unzip"),
    "decompile_java":          ("jdecompiler",    "J-Decompiler"),
    "chat_agent_executer":     ("executer",       "Executer"),
    "chat_agent_pythonxer":    ("pythonxer",      "Pythonxer"),
    "chat_agent_dockerer":     ("dockerer",       "Dockerer"),
    "chat_agent_kuberneter":   ("kuberneter",     "Kuberneter"),
    "chat_agent_ssher":        ("ssher",          "SSHer"),
    "chat_agent_scper":        ("scper",          "SCPer"),
    "chat_agent_pser":         ("pser",           "PSer"),
    "chat_agent_sqler":        ("sqler",          "SQLer"),
    "chat_agent_mongoxer":     ("mongoxer",       "Mongoxer"),
    "chat_agent_jenkinser":    ("jenkinser",      "Jenkinser"),
    "chat_agent_gitter":       ("gitter",         "Gitter"),
    "chat_agent_file_creator": ("filecreator",    "File-Creator"),
    "chat_agent_move_file":    ("mover",          "Mover"),
    "chat_agent_deleter":      ("deleter",        "Deleter"),
    "chat_agent_apirer":       ("apirer",         "Apirer"),
    # Playwrighter is state-changing — it drives a real browser, submits
    # forms, logs into sites and downloads files. Read-only steps
    # (extract_text/screenshot) share the same agent_key so a mixed flow
    # renders as one "List of Playwrighter Operations" table.
    "chat_agent_playwrighter": ("playwrighter",   "Playwrighter"),
    "chat_agent_send_email":   ("emailer",        "Emailer"),
    "chat_agent_telegrammer":  ("telegrammer",    "Telegrammer"),
    "chat_agent_whatsapper":   ("whatsapper",     "Whatsapper"),
    "chat_agent_notifier":     ("notifier",       "Notifier"),
    "chat_agent_legacybufferkeys": ("legacybufferkeys", "LegacyBufferKeys"),
    "chat_agent_kyber_cipher": ("kybercipher",    "Kyber Cipher"),
    "chat_agent_kyber_deciph": ("kyberdecipher",  "Kyber Deciph"),
    # Keyboarder is state-changing — keystrokes target the foreground
    # window. Shoter remains read-only (it only observes the screen).
    "chat_agent_keyboarder":   ("keyboarder",     "Keyboarder"),
    # Mouser is state-changing — moving the pointer and clicking fires
    # button events at whatever window is at the target coordinates and
    # may switch the foreground window. Captured under its own agent_key.
    "chat_agent_mouser":       ("mouser",         "Mouser"),
    # Windower is state-changing — it moves / resizes / minimizes / maximizes
    # / restores / closes / pins application windows (focus-only and the
    # read-only ``list`` action share the same agent_key so a mixed flow
    # renders as one "List of Windower Operations" table).
    "chat_agent_windower":     ("windower",       "Windower"),
    # Kalier is state-changing — it drives Kali offensive-security tooling
    # (nmap / gobuster / nikto / sqlmap / metasploit / hydra / john / ...) and
    # arbitrary shell commands on a Kali box via the MCP-Kali-Server API. The
    # read-only ``health`` probe shares the ``kalier`` agent_key so a mixed
    # flow renders as one "List of Kalier Operations" table.
    "chat_agent_kalier":       ("kalier",         "Kalier"),
    # Terminater types real commands into VISIBLE terminals the user supervises. The generic
    # wrapped-agent fallback already captures it; this entry only gives the table its native
    # "Phosphor Console" caption gradient defined in agent_page.css.
    "chat_agent_terminater":   ("terminater",     "Terminater"),
    # The document family. Both are state-changing and both carry an explicit
    # entry ONLY so they get a native caption gradient (PDFer "Crimson
    # Parchment", LaTeXer "Scholar's Vellum") — the generic fallback would
    # capture them anyway, but would derive the plain default caption.
    "chat_agent_pdfer":        ("pdfer",          "PDFer"),
    "chat_agent_latexer":      ("latexer",        "LaTeXer"),
    # NetSpeed-Calculator measures rather than mutates, but the completeness
    # contract is absolute: EVERY Multi-Turn agent gets a row. agent_key drops
    # the dash to match .exec-report-caption-netspeedcalculator.
    "chat_agent_netspeed_calculator": ("netspeedcalculator", "NetSpeed-Calculator"),
    # The two controllers: her own chat page, and Tlachihuani.
    "chat_agent_tlamatini_controller": ("tlamatinicontroller", "Tlamatini-Controller"),
    "chat_agent_tlachihuani_controller": ("tlachihuanicontroller", "Tlachihuani-Controller"),
    # ACPX child-process launchers and the Skill harness invoker —
    # spawn / send / send_and_wait / kill / relay all share the ``acpx``
    # agent_key so they merge into one "List of ACPx Operations" table;
    # invoke_skill gets its own ``skill`` table.
    "acp_spawn":               ("acpx",           "ACPx"),
    "acp_send":                ("acpx",           "ACPx"),
    "acp_send_and_wait":       ("acpx",           "ACPx"),
    "acp_kill":                ("acpx",           "ACPx"),
    "acp_relay":               ("acpx",           "ACPx"),
    "invoke_skill":            ("skill",          "Skill"),
}
```

Direct @tool calls and wrapped `chat_agent_*` launches that correspond to the same agent share an `agent_key` on purpose — their rows merge into one "List of <Agent> Operations" table.

### ⚠️ Completeness contract (2026-06-07): EVERY Multi-Turn agent is captured — `_EXEC_REPORT_TOOLS` is no longer the gate

The map above is **no longer the gate for *whether* an agent is captured.** The Exec report must show **every agent that actually runs during a Multi-Turn request** — observational/output agents (Talker, Whisperer, Shoter, Camcorder, Recorder, AudioPlayer, VideoPlayer), read-only LLM agents (Crawler, Prompter, Summarizer, File-Interpreter/Extractor, Image-Interpreter, Monitor-*, RecMailer, Asker, Sleeper), AND any **newly-created** agent — all of them. (Previously the observational/read-only agents were intentionally absent; that produced the bug where a Talker run with Exec-report ON generated **no tables at all**.)

Capture is now driven by **`mcp_agent.py::_resolve_exec_report_spec(tool_name)`**, which resolves in order: (1) the curated `_EXEC_REPORT_TOOLS` map (still wins — for shared agent_keys that merge a direct @tool with its wrapped launch, nicer display casing, and a CSS-matched caption gradient); (2) a **generic fallback** that captures ANY wrapped `chat_agent_*` not in `_MANAGEMENT_TOOLS`, deriving `agent_key` from the registry spec key (separators stripped) and `agent_display` from `spec.display_name`. So a brand-new Multi-Turn agent is captured the instant it is wired as a `chat_agent_*` tool, with **zero** changes to `_EXEC_REPORT_TOOLS`.

The ONLY tools never captured: the management/polling helpers in `_MANAGEMENT_TOOLS` (`chat_agent_run_*`, `window_present`, `agent_stat_getter`, `get_current_time`) and direct read-only @tools (`googler`, `launch_view_image`). The visual canvas ACPXer node is not an LLM tool so it still contributes no rows. Entries in `_EXEC_REPORT_TOOLS` are therefore an **optional refinement**, not a requirement — a Multi-Turn agent with no entry there is still captured via the generic fallback and rendered with the default caption background (`.exec-report-caption` in `agent_page.css`).

**Worked example — MCP Doctor (`chat_agent_mcp_doctor`)**: this Multi-Turn agent has **no** `_EXEC_REPORT_TOOLS` entry, yet it is captured automatically by `_resolve_exec_report_spec` (generic fallback → `agent_key="mcpdoctor"`, display `MCP Doctor`) and renders with the default caption. (The genuinely newest wrapped agent, `chat_agent_flowcreator` (2026-07-22), is captured exactly the same way — generic fallback → `agent_key="flowcreator"`, display `FlowCreator`, no `_EXEC_REPORT_TOOLS` entry needed.) This is the expected behavior for every new wrapped `chat_agent_*` — no Exec-report code is written.

**NOT captured — the External MCP surface.** The 10 External-MCP supervisor tools (`external_mcp_status` / `reconnect` / `doctor` / `runtime_status` / `runtime_install` / `list_tools` / `call` / `import` / `set_active` / `wait`) and the lazily-bound `ext__<server>__<tool>` remote tools are **not** in the Exec Report — they are not `chat_agent_*` tools and so do not hit the wrapped-agent fallback (and they are not in `_EXEC_REPORT_TOOLS`). The static **MCP Doctor agent** (`chat_agent_mcp_doctor`) IS captured (above); the live `external_mcp_*` tools are not.

**Note on the visual ACPXer agent**: ACPXer is a *canvas* workflow node, not an LLM-invoked tool, so it does NOT contribute rows to `_EXEC_REPORT_TOOLS`. The Exec Report only covers tools the LLM calls in Multi-Turn mode. When the LLM drives ACPX via `acp_spawn` / `acp_send` / `acp_send_and_wait` / `acp_kill` / `acp_relay`, those calls already merge into the "List of ACPx Operations" table under `agent_key="acpx"`. If a future wrapped chat-agent (`chat_agent_acpxer`) is added so the LLM can launch the visual ACPXer node from chat, register it as `("chat_agent_acpxer", ("acpxer", "ACPXer"))` so it gets its own table — distinct from the existing `acpx` rows, since the visual surface is a different operational concept (one canvas node = one full lifecycle, vs. the 12 tools' fine-grained primitives).

## Pipeline

1. **Capture** — `MultiTurnToolAgentExecutor._invoke_tool()` checks `_EXEC_REPORT_TOOLS.get(tool_name)` after every tool invocation. If the tool is in the map, it appends `{tool_name, agent_key, agent_display, command, success}` to `self._exec_report_entries`. Capture is **unconditional** (ignores the per-request flag) — this prevents a future whitelist-style bug from silently hiding data. **Capture also fires on the `tool.invoke(...)` exception path** with `success=False`, so ACPX/Skill rows still appear when the underlying CLI is missing on PATH, the harness raised, or the args were malformed (exactly the cases the user most needs to see). `_extract_exec_report_command(tool_input, tool_name)` is tool-name-aware: ACPX `acp_spawn` renders as `[<agent_id>] <task>`, `acp_send` as `[<session_id>] <text>`, `acp_kill` as `kill <session_id>`, and `invoke_skill` as `<skill_name>(<args>)`.
2. **Flag** — `self._exec_report_enabled` is set from `payload["exec_report_enabled"]` at the start of `invoke()`. It only gates whether the entries are surfaced in the return dict under the `exec_report_enabled` key, not whether they are captured.
3. **Return** — `_build_result_dict()` always emits `exec_report_entries` (list) and `exec_report_enabled` (bool) alongside `output` and `tool_calls_log`. Since v2.3.2 it first calls `_settle_open_runs()`, one last look at every run that is still open, so a row shows how its run really ended.
4. **Chain forward** — `UnifiedAgentChain.invoke()` (and `UnifiedAgentRAGChain.invoke()`) pick up `exec_report_entries` from the executor's result and only add it to their own `result_dict` when the incoming payload had `exec_report_enabled=True`. **Note: `exec_report_enabled` is in `UnifiedAgentChain.invoke`'s payload-rebuild whitelist — removing it silently breaks the whole feature** (see `docs/claude/recent-fixes.md`).
5. **Global state handoff** — `ask_rag()` in `rag/interface.py` stores `last_exec_report_enabled` and `last_exec_report_entries` in `global_state` after the chain returns.
6. **Consumer** — `AgentConsumer.queue_llm_retrieval()` reads from `global_state`, clears immediately (to prevent leakage into the next request), and passes both to `process_llm_response`.
7. **Render** — `_render_exec_report_html(entries)` in `services/response_parser.py` groups entries by `agent_key` in **first-appearance order** (not alphabetical) and emits one `<table class="exec-report-table exec-report-<agent_key>">` per unique agent, with caption `List of <agent_display> Operations`. Empty input returns `""`. The status cell reads SUCCESS or FAILURE, or RUNNING / STOPPED (class `exec-report-unfinished`, amber) for a run that has not ended by itself.
8. **Append (boundary-isolated)** — `process_llm_response()` joins the exec-report HTML onto `llm_response` **only when `exec_report_enabled=True`**, but it does NOT bare-concatenate: it prefixes the system section (exec tables + any denial banner) with the `EXEC_REPORT_BOUNDARY` sentinel (`<!--TLAMATINI_EXEC_REPORT_BOUNDARY-->`). The frontend (`agent_page_chat.js::buildAutomatedMessageElement`) splits on that marker and parses each half in its **own `innerHTML`**, so a malformed/unclosed HTML answer table can never foster-parent the exec tables into itself. **Keep the `EXEC_REPORT_BOUNDARY` constant byte-identical in `response_parser.py` and `agent_page_chat.js`.** See `docs/claude/recent-fixes.md` (2026-06-05).
9. **Persist (strict ordering contract)** — `save_message(bot_user, llm_response, ...)` **must run AFTER the exec-report HTML has been appended to `llm_response`**, not before. This is the only reason reloading the chat history restores the per-agent tables verbatim. The ordering inside `process_llm_response()` is therefore: (a) strip `END-RESPONSE` and artifacts, (b) append exec-report HTML, (b2) append the **Ask-Execs denial banner** if `exec_report_denied` is present (see below), (c) **then** `save_message`, (d) broadcast over WebSocket. *(An earlier revision ran an LLM SUCCESS/FAILURE classification of the prose answer here; that step and its classifier `answer_analizer.py` were removed 2026-07-06.)* Moving `save_message` back above step (b) — as an earlier revision of the file did — silently breaks exec-report persistence across chat reloads while leaving the live-broadcast path working, which makes the regression invisible in manual testing until the user reloads the page. Do not reorder these steps. Since 2026-09-30 `save_message` also RETURNS the saved row's id and step (d) broadcasts it as `message_id`, so the answer card can offer **Drop**; the broadcast therefore depends on the save, which is one more reason the order is fixed. Because the tables and the denial banner are part of that ONE saved row, dropping an answer card removes its Exec Report tables with it — the tool runs themselves are not undone.

## Interplay with Ask Execs (the denial banner)

When the **Ask Execs** toggle is on (a Multi-Turn-only modifier — see `docs/claude/multi-turn.md`) and the user **denies** a tool, the executor halts the chain and emits `exec_report_denied` alongside `exec_report_entries`. Two consequences for the Exec report:

- The **denied tool never executed**, so it does **not** appear in `exec_report_entries` — only the tools that actually ran (before the denial) are captured, exactly as for any normal run.
- `services/response_parser._render_exec_denied_banner(exec_report_denied)` renders a big red "Execution interrupted" banner naming the denied Tool/MCP/Agent + its program/shell/parameters. It is appended in `process_llm_response()` **after** the exec-report tables (step c2 above) and **before** `save_message`, so the user sees what *did* run, then the stop. **The banner is independent of `exec_report_enabled`** — it always shows on a denial; only the tables are gated on the toggle. CSS lives in `agent_page.css` under `.exec-denied-*`.

## Success/failure classification — deterministic engine + closed vocabulary (`agent_verdict.py`, 2026-08-16, v1.48.15)

The verdict on each row is still the single `call_success` variable computed at the top of `_invoke_tool()` (so the row, the dedup logic, the repetition detector and the `tool_calls_log` can never disagree) — but **how that boolean is derived changed**. It is no longer plain string-sniffing of the exit code; it is decided by **`agent/agent_verdict.py`**, a deterministic expert system.

### Why (the bug it exists to kill)

Two completely different questions were being collapsed into one string:

| | question | answer lives in |
|---|---|---|
| PROCESS | "did the child exit 0?" | the exit code — **one bit** |
| AGENT | "did the agent do the job, and what did it FIND?" | its `INI_SECTION` self-report — **a typed record** |

`tools._launch_wrapped_chat_agent` set `payload["status"]` from the exit code, and `_maybe_promote_section_fields_to_payload` then tried to lift the agent's own `status:` in with **`payload.setdefault(key, value)`** — a silent NO-OP on exactly the key that mattered. The agent's truthful self-report was **discarded**. Live consequence (Angela, LaTeXer wizard STEP 4): a linter asked to check a deliberately broken document found the bug exactly as designed, and the Exec Report stamped that row a red **FAILURE**.

### The rule table (ORDER IS THE ALGORITHM)

A lexer/parser turns the self-report into a typed AST (`SectionNode` → `KVNode` → coerced values); an ordered production-rule table then decides:

| rule | fires on | verdict |
|---|---|---|
| R1 | no self-report at all | the exit code |
| R1.logged_error | no self-report, exit code 0 or unknown, but the agent's own log holds an ERROR line or a `NOTHING DONE: ` line | **FAILED** |
| R2 | the agent declares `error` / `failed` (`AGENT_ERROR_STATUSES`) | **FAILED** |
| R3 | `refused` / `not_found` / `not_unique` / `engine_unavailable` … (`WORK_NOT_DONE_STATUSES`) — the work did NOT happen | **FAILED** |
| R3b | the output is degraded/compromised — `tokens_only`, `compiled_with_errors`, `operator_required` … (`WORK_DEGRADED_STATUSES`) | **FAILED** |

> **Terminater (2026-10-19, on `main`).** Its words are placed in the same sets: `completed`, `opened`, `typed`,
> `killed`, `focused`, `warned` are intact completions (`WORK_COMPLETED_STATUSES`); `command_failed` (the command
> exited non-zero) and `hung` (it stopped answering) are degraded (`WORK_DEGRADED_STATUSES`, R3b): the terminal
> worked and the requested work did not, so the row is red; `operator_required` is degraded and `aborted` is
> not-done (`WORK_NOT_DONE_STATUSES`, R3). Numeric results travel in `exit_code`, never in `status:`.
| R4 | a read-only diagnostic ran to completion — `invalid`, `findings`, `no_matches`, `listed` … (`DIAGNOSTIC_COMPLETED_STATUSES`) | **SUCCESS** |
| R5 | an explicit `success:` / `ok:` boolean | that boolean |
| R6 | a non-zero `errors:` count (`"0"` is **not** a failure) | **FAILED** |
| R7 | nothing decisive + non-zero exit | **FAILED** |
| R7b | the agent names an intact completion — `ok`, `completed`, `sent`, `created` … (`WORK_COMPLETED_STATUSES`) | **SUCCESS** |
| R7c.logged_error | a self-report without any `status:`, exit code 0, and an error in the agent's own log | **FAILED** |
| R8b | a non-empty `status:` token belongs to no vocabulary | fail-open **SUCCESS**, with the unknown token named in the rule evidence |
| R8 | no failure signal found | **SUCCESS** |
| R0.still_running | the run has not ended | neither: the row reads **RUNNING** |
| R0.stopped | the run was stopped before it ended | neither: the row reads **STOPPED** |
| R0.no_sign_of_life | the run has not ended and shows no sign of life | **FAILED** |

**R4 MUST outrank R5 and R6.** A linter that worked perfectly reports `status: invalid` **and** `success: False` **and** `errors: 2` in the same breath — the last two describe the **document**, not the agent. Testing them before R4 is precisely the bug this engine was written to kill.

### A run that has not ended, and work that was only logged (v2.3.2, 2026-12-27)

Two kinds of false green rows existed until v2.3.2:

1. **A launch that was still running was green.** The launch call returns after a few seconds with `status="running"`, and the row was judged at that moment and never again. Now `mcp_agent._run_rows` remembers which rows belong to which `run_id`; every later look (`chat_agent_run_wait`, `_status`, `_log`, `_stop`) settles them through `_settle_run_rows()`; and `_settle_open_runs()` takes one last look before the report leaves. A run that is still going reads **RUNNING** and one that was stopped reads **STOPPED**. A run that was stuck when it was stopped stays red.
2. **An agent that did nothing, or only logged its error, exited 0 and was green.** `read_own_log()` reads the agent's own log (up to 20 MB, else its excerpt) and `scan_log()` looks for an ERROR line, or for `NOTHING DONE: ` at any level.

The agent's own `status:`, `success:` and `errors:` still decide first. A logged error counts only where the self-report says nothing (R1 and R7c). These lines never count: text inside a section body (a fetched page may hold the word ERROR), errors marked `⚠`, rulers, housekeeping lines (`PID file`, `Failed to start agent`, `Agent script not found`, `WAITING FOR AGENTS`, `Failed to remove status file`), and CRITICAL, which the monitors and Notifier use for a detection.

### Contract (do NOT weaken)

- The agent's own self-report **OUTRANKS** the process exit code. An exit code is one bit; the self-report is a typed record.
- A self-report is **NEVER** dropped or overwritten. On a key collision the process view stays under `<key>` and the agent view lands on `agent_<key>` — **both** survive (`reconcile_payload_verdict`, called from `tools.py`). Never collapse them back into one key.
- A **read-only diagnostic that reports an adverse finding has SUCCEEDED** — the finding is the DELIVERABLE. A red row means no clean requested deliverable: the agent malfunctioned, the work did not happen, or the result is degraded. It never means merely *"the diagnostic found something"*.
- A fault-tolerant path is green only when the deliverable remains whole. legacy `partial_interpreter_*` and `merge_fallback_concat` are degraded/red because the configured visual analysis is incomplete; `tokens_only` cannot be successful speech because no audible result exists.
- **FAIL-OPEN**: every parse/coercion error resolves to "no opinion" and falls through to the next rule. Nothing in here may raise into a caller — a verdict engine that can break the chat path is worse than the mislabelled row it fixes.
- **100% DETERMINISTIC** — no model call, no heuristics. A probabilistic verdict engine could not be trusted to say whether something failed, and would cost a round-trip on every tool call.
- `mcp_agent._result_is_failure` honours the engine **only when `verdict.source == "agent"`**; every other case falls through to the legacy classifier, so ACPX / External-MCP / plain-text envelopes are untouched (`{"ok": false}` still goes red).
- **ACPX rows became truthful in v1.51.2 (2026-09-07)** without any change here. An ACP child that refused, could not authenticate, had no credit or printed nothing used to exit **0** and land in the Exec Report as a GREEN row; `agent/acpx/child_health.py` now classifies the child's real output and `tools._ok_unless_blocked` emits `{"ok": false, "code": "PERMISSION_BLOCKED" | "AUTH_FAILED" | …}`, which this same legacy `{"ok": false}` branch renders red. The lesson generalises: **an exit code is one bit and cannot describe what a sub-agent did** — the same reason `agent_verdict.py` exists for pool agents. See `docs/claude/acpx.md` → *The delivery verdict*.
- The status vocabulary has **exactly ONE definition**: five pairwise-disjoint sets in `agent_verdict.py`, united as `KNOWN_STATUSES`. `mcp_agent` aliases the shared definitions. Two copies would drift, and a drifted copy silently mis-colours rows. Do **NOT** re-inline it.
- `agent/test_status_vocabulary.py` statically scans every shipping pool-agent source, extracts literal status tokens, rejects unknown/malformed/duplicated classifications, and rejects numeric exit-code variables interpolated into `status:`. Kuberneter is the canonical corrected shape: `returncode: <number>`, `success: true|false`, `status: ok|failed`.
- Stdlib only, and it imports nothing from `agent.*` — so it can never create an import cycle between `tools.py` and `mcp_agent.py` (both import it), and behaves identically frozen and from source.
- **A row follows its run to the end (v2.3.2).** Never judge a row only when the agent is launched, and never paint an unfinished run green: RUNNING and STOPPED are neither success nor failure.

Pinned by `agent/test_agent_verdict.py`, `agent/test_exec_report_verdict.py`, `agent/test_exec_report_green_rows.py` (v2.3.2: logged errors, unfinished runs, real agent runs), and `agent/test_status_vocabulary.py` (vocabulary shape, repository-wide token extraction, degraded results, completed results, unknown-token provenance, rule neutrality, and Kuberneter's numeric-status regression). Full story: `docs/claude/recent-fixes.md` (2026-08-06 origin; 2026-08-16 closed-vocabulary extension).

**Corollary for agent authors**: your agent's `status:` field is load-bearing — it is read, not decoration. Reuse a token from `KNOWN_STATUSES`; put numeric process results under `returncode` or `exit_code`, never `status:`. If your agent is a **read-only diagnostic**, exit `0` and report the finding in `status` / `errors`; do **not** tie the process exit code to how clean the user's input was. See LaTeXer's `validate_tex` and Kuberneter's structured result for the canonical diagnostic and CLI examples.

**When your agent does nothing, say so (v2.3.2).** If it exits 0 without doing the work, log one line with `NOTHING DONE: ` and the reason, or log the cause as an ERROR. Log as an ERROR only what made the work fail; an attempt that a later one repairs is a WARNING. Otherwise a row without a `status:` turns green.

## Styling contract

Each `agent_key` needs a matching `.exec-report-caption-<agent_key>` CSS rule in `agent/static/agent/css/agent_page.css`. The gradient must **mirror the `.canvas-item.<agent_key>-agent` rule in `agentic_control_panel.css`** so the table feels native to the agentic UI. Also add a `.exec-report-<agent_key> .exec-report-cmd { border-left: 3px solid <primary>; }` accent. Dark-captioned tables additionally need an entry in the selector list of the `thead th` dark-tinted override rule.

## Adding an agent to the report (MANDATORY: every Multi-Turn agent must appear)

**Capture is now automatic.** Any agent you make Multi-Turn-callable (a wrapped `chat_agent_<name>` tool — see `create_new_agent.md` Step 7.5) is captured by `_resolve_exec_report_spec` with **no Exec-report code at all**, and rendered with the default caption background. So the baseline requirement is simply:

0. **(MANDATORY) Verify** your new Multi-Turn agent shows up: run it in Multi-Turn with **Exec report ON** and confirm a "List of <Agent> Operations" table appears. A Multi-Turn agent that produces no Exec-report row is a defect (this was the Talker bug). `python manage.py test agent.tests.ExecReportCaptureTests` includes an AUDIT test (`test_every_multiturn_agent_is_capturable_including_observational`) that fails if ANY wrapped chat-agent resolves to no row — so a regression is caught automatically.

**Optional refinement** (nicer styling / shared keys) — only if you want a native caption gradient or to merge a direct @tool with its wrapped launch:

1. `agent/mcp_agent.py` → add one entry to `_EXEC_REPORT_TOOLS` — `"<tool_name>": ("<agent_key>", "<Display Name>")` (use this to share an `agent_key` between a direct @tool and its `chat_agent_*` launch, or to fix the display casing the generic fallback derives).
2. `agent/static/agent/css/agent_page.css` → add `.exec-report-caption-<agent_key>` + `.exec-report-<agent_key> .exec-report-cmd` rules using the canvas-item gradient (otherwise the readable default `.exec-report-caption` background is used).
3. If the caption background is dark, also add `.exec-report-<agent_key> thead th` to the `color: #f5f5f5; background: rgba(0, 0, 0, 0.55)` selector list.

Then run `python manage.py test agent.tests.ExecReportCaptureTests` — the set exercises capture + grouping + render-order + flag-gating + the all-agents audit generically, so no per-agent test is needed.

## Files involved

- `agent/agent_verdict.py` — **the deterministic verdict engine** (parser + ordered rule table + five disjoint status sets + `KNOWN_STATUSES`). Imported by BOTH `tools.py` (`reconcile_payload_verdict`) and `mcp_agent.py` (`classify_payload`, shared aliases); stdlib-only, imports nothing from `agent.*`
- `agent/tools.py` — `_launch_wrapped_chat_agent` builds the payload and calls `agent_verdict.reconcile_payload_verdict(payload)` so the agent's self-report survives beside the process view
- `agent/mcp_agent.py` — `_EXEC_REPORT_TOOLS`, `_extract_exec_report_command`, `_invoke_tool` capture, `_result_is_failure` (honours the engine when `verdict.source == "agent"`), `_build_result_dict` emission
- `agent/rag/chains/unified.py` — payload whitelist **must** include `exec_report_enabled`; forward `exec_report_entries` on the way back
- `agent/rag/interface.py` — `global_state` handoff (`last_exec_report_enabled`, `last_exec_report_entries`)
- `agent/consumers.py` — `queue_llm_retrieval` reads state, passes to parser
- `agent/services/response_parser.py` — `_render_exec_report_html(entries)` + append-to-answer in `process_llm_response`
- `agent/static/agent/css/agent_page.css` — per-agent caption gradient and command-cell accent rules
- `agent/static/agent/js/agent_page_state.js`, `agent_page_init.js` — checkbox state + `exec_report_enabled` in WebSocket send
- `agent/templates/agent/agent_page.html` — **Exec Report** toolbar checkbox
- `agent/tests.py` — `ExecReportCaptureTests` (6 tests) + regression guards in `LoadedContextFallbackTests`
- `agent/test_agent_verdict.py` — pins the parser, original rules, **rule ORDER**, provenance, totality, and both call sites
- `agent/test_status_vocabulary.py` — repository-wide AST guard for every pool-agent status token, all five vocabularies, degraded/completed/unknown behavior, and the Kuberneter status shape
- `agent/test_exec_report_verdict.py` — the row-level regression that a completed diagnostic renders green
- `agent/test_exec_report_green_rows.py` — 24 tests: logged errors and `NOTHING DONE: `, rows that follow their run, RUNNING / STOPPED, and real runs of Deleter, File-Extractor, File-Interpreter and Apirer
- `agent/run_liveness.py` — how long a running agent has shown no sign of life (see `multi-turn.md` → *Waiting for an agent*)

## Desktop control and flow contracts — 2026-09-15

Mouser now resolves explicit physical, window and screenshot coordinates; Keyboarder binds Unicode/key delivery to a verified window; Shoter publishes capture geometry. `input_sent` is delivery evidence, not application success, and a failed or interrupted input segment must be observed before replay.

Parametrizer derives its parser registry from current contracts and validates complete typed mappings. FlowCreator selects from all 95 installed agents and validates the generated graph before publishing; FlowHypervisor separates execution, kill and observation relationships and uses current desktop receipts/timing. GUI-Manager remains design only.

See [configuration, examples and limitations](../desktop-input-and-flow-contracts.md), the [complete generated coverage inventory](../agent-coverage.md), and the [GUI-Manager design](../GUI-Manager-design.md).

## PDFer catalog, styles and audit results — 2026-09-15

`chat_agent_pdfer` retains the existing verdict vocabulary. `mode: styles` reports `status: inspected` and returns the 24-style catalog in the response body; it leaves PDF paths empty and page count zero. Present this as catalog discovery, not a created document.

Atelier renders include `style` and `style_family` in `INI_SECTION_PDFER` alongside semantic `nuance`, palette, repairs and operation fields. These fields identify the chosen design; they are not a layout verdict. `style: auto`/`style_family: semantic` identifies the automatic theme path. An unknown explicit style produces a diagnostic and retains that path.

A PDF can have `status: created` while its audit reports findings. Use the actual `layout_clean` value and diagnostic body, including overlap, off-sheet, blank-page and contrast findings. An empty audit field means no audit result was supplied. `repairs` names adjustments applied during layout, not an assurance that every issue was fixed. The existing **Crimson Parchment** Exec Report row gradient is UI styling, separate from document style IDs. [Full PDFer contract](../../Tlamatini/agent/agents/pdfer/STYLES.md).

## LaTeXer catalogue and design metadata — 2026-09-15

`chat_agent_latexer` still uses the existing deterministic verdict vocabulary. The new `list_styles` action reports `status: listed`, `success: true`, `style_count: 30` and `distribution: not_probed`: the catalogue was returned, with no PDF or compiler probe. Display that as a successful catalogue operation, not a successful compilation.

`style`, `style_family`, `style_mode` and `style_count` are structured design metadata. They do not establish compilation or layout success. Continue using the agent's `status`/`success` and diagnostics; `compiled_with_errors` and degraded repairs must not be presented as clean builds. The existing **Scholar's Vellum** Exec Report row theme is separate from the 30 document styles and is not a `style` ID. The normal agent result does not gain a PDFer-style `layout_clean` field: rendered bounds checks belong to the developer verifier. [LaTeXer guide](../../Tlamatini/agent/agents/latexer/STYLES.md).

## PPTXer layout evidence — 2026-09-15

PPTXer continues to emit `INI_SECTION_PPTXER`. A `created_with_findings` result means the presentation was written but its audit found defects or measurement errors; retain that qualification in the Exec Report. A `created` status alone does not prove that the layout was audited: read `layout_clean`, `ground_truth`, `render_tier`, `slides_rendered`, and the report's confidence/skipped levels together.

Native rendering and frame measurements are distinct from the geometric preview. Incomplete rendered coverage or native measurement errors prevent a clean native verification claim. Palette/style names and successful file creation are metadata, not visual evidence. The [PPTXer guide](../../Tlamatini/agent/agents/pptxer/STYLES.md) documents the 36 treatments and the dated test scope without changing the verdict vocabulary.

## Image/video error reporting and recovery (2026-09-26)

Image/video model failures accumulate in one shared, themed, non-modal fatal-error dialog with an audible notification. Tlamatini keeps running: preserve its retry/tactic ladder, cancellation controls and configured flow recovery routes. Keep the configured model identities; never report a surviving observer or raw concatenation as successful analysis. Dismiss hides the dialog while retaining its history; new failures reopen it. See [the shared behavior and verification contract](../visual-analysis-errors.md).
