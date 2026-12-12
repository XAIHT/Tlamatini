<!--
═══════════════════════════════════════════════════════════════════
  ✦  T L A M A T I N I  ✦   —   "one who knows"
  Created by  Angela López Mendoza   ·   @angelahack1
  Developer · Architect · Creator of Tlamatini
  Tlamatini Author Banner — do not remove (Angela's name is kept in every build)
═══════════════════════════════════════════════════════════════════
-->
# Tlamatini — Creating a New MCP or Tool

> Latest released version: **[v2.0.0](../changes/2026-12-12-v2.0.0.md)**.

## Existing Interactor tool: multiple documents

This change extends the existing module/tool; do not register a second tool or
workflow agent. `documents` returns metadata for open Canvas tabs without
reading every buffer or replacing the last verified snapshot. After `read`,
`activate` takes an exact `target_document_id`, verifies the current source
document/revision and returns the selected target snapshot. Future edits use
that target's identity. Duplicate filenames are not interchangeable IDs.

The account and browser-client routing still applies. A document switch stops
in-progress typing; PDF tabs supply document metadata but no editable buffer.
Open/new may add a text tab even while a PDF or dirty text document is active,
preserving both. These operations never implicitly select documents as ordinary
chat context. See [Interactor](../interactor.md) and [Canvas](../canvas-editing.md).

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

## Models for wrapped agents and standalone MCP

Wrapped chat resolves central model settings before explicit tool arguments.
The root `tlamatini_mcp_server.py` instead resolves `@config`/missing template fields
before merging invocation overrides, carries `model_settings.py` into its runtime
and sets `CONFIG_PATH` for the child outside the ordinary agents tree. Canvas
literals are not a global preference. Preserve inherited strings when generating
tool/flow arguments; do not volunteer hardcoded model names. External MCP servers
and ACPX CLI provider models retain their own settings. See
[model configuration](../model_configuration.md) for all 38 fields and checks.

## Post-quantum tools in chat and stdio

KyberKeyGen, KyberEncryptor, KyberDecryptor, KyberSigner, KyberVerifSign and KyberCertIssuer are native workflow templates. Chat uses one wrapper per template in `chat_agent_registry.py`. The root stdio server derives each tool from the directory name and `config.yaml`. All six use the local engine. They require no additional context provider, external MCP server or ACPX registration.

Use the [tool name matrix](../../TLAMATINI_MCP.md), [file and certificate guide](../post-quantum-agents.md), [installed create-new-MCP skill](../../Tlamatini/agent/skills_pkg/create_new_mcp/SKILL.md) and [MCP integration guide](../../Tlamatini/.mcps/create_new_mcp.md). Keep `chat_agent_kyberkeygen` distinct from the legacy `chat_agent_legacybufferkeys`.

## First Decision: Classify the request

| Type | Description | Example |
|------|-------------|---------|
| **Tool only** | Model performs an action on demand during unified-agent execution | run command, start agent, unzip, decompile |
| **MCP-backed context provider only** | System fetches context before the main chain responds | system metrics, file search, inventory |
| **Both** | Needs pre-fetched context AND a separate action tool | Rare - most are one or the other |

> **Not in this table: External MCPs.** The config-driven **universal MCP client** (the "External MCPs" era, 2026-06) is a fourth, clearly-separate surface — it lets Tlamatini use the tools of ANY external MCP server declared in a JSON catalog, with no per-server code. It is NOT one of the two `Mcp`-model context-provider checkboxes, NOT a `@tool`, NOT a wrapped chat-agent, and NOT ACPX. See **External MCPs (config-driven universal MCP client)** below.

## Tool-Only Workflow
1. Implement `@tool` function in `tools.py` (sync, returns strings)
2. Resolve bundled paths for both frozen and source modes
3. Register it in `tools.tool_gate_table()` (2026-10-02: the ONE gate list `get_mcp_tools()`, Compact mode and the Configure dialogs' cost labels all read) with its Tool-row key and, if a canvas agent also gates it, that agent's display name
4. Seed a `Tool` row via new migration — ⚠️ required, not optional, since the Compact mode switch (2026-10-02): outside Compact mode a gate with no Tool row fails OPEN, but while the toolbar's **Compact mode** box is ON `get_mcp_tools()` reads a gate with NO row as **OFF**, so an un-seeded tool is invisible to the model
5. Frontend: usually NO changes needed (tool UI is dynamic)
6. Only usable in unified-agent mode

## MCP Context Provider Workflow
1. Create `mcp_<name>_server.py` + `mcp_<name>_client.py`
2. Create sidecar chain `chain_<name>_lcel.py`
3. Wire startup in `apps.py` + `startserver.py`
4. Extend `factory.py` (import, sync wrapper, status key mapping, patched invoke)
5. Choose payload field and update all main chains
6. Seed `Mcp` row + update frontend MCP checkboxes (hardcoded, not dynamic!)
7. Verify persistence and reconnect behavior

## Key Warnings
- `factory.py` recognizes ONLY `System-Metrics` and `Files-Search` by description
- MCP UI is hardcoded for two checkboxes (unlike dynamic tool UI)
- `get_mcp_tools()` returns LangChain tools, NOT MCP services
- Tool status keys are handwritten and can drift from seeded DB descriptions
- Adding `Mcp` row without extending `factory.py` does NOTHING
- "MCP" in the two `Mcp`-model checkboxes is unrelated to the **external MCP servers** that some pool agents drive (e.g. STM32er → STM32 Template Project MCP, Kalier → MCP-Kali-Server). Those agents bundle a **self-contained inline MCP/JSON-RPC client** in `agents/<name>/<name>.py` (stdlib-only, no `mcp` dep in the pool) so they work identically in source and frozen builds — they do NOT go through `factory.py` or the `Mcp` toggle rows. STM32er additionally **self-provisions** its server: with an empty `stm32_mcp_server_script` it auto-bootstraps the MCP (git clone → GitHub-zip fallback → pip-install `mcp`+`pyserial`) on first use.

---

## External MCPs (config-driven universal MCP client)

A separate, config-driven runtime — added in the **"External MCPs" era** (week of 2026-06-09 → 2026-06-17) — that lets Tlamatini use the tools of **ANY external MCP server** declared in a JSON file, with **no hardcoding**. The catalog uses the same `mcpServers` shape Claude Code's `.mcp.json` uses, so a server config copied from Claude Code drops straight in.

This is **distinct from all three of the surfaces above** — see the contrast block at the end of this section.

### Engine & catalog

- **Engine**: `agent/external_mcp_manager.py`.
- **Catalog**: `agent/external_mcps.json`, resolved **next to `config.json`** (install root in frozen mode, `agent/` in source). It is **USER STATE** — preserved across self-update (like `config.json` / the DB) and **redacted** in the self-modify snapshot.
- **Active set is capped at 5** (`MAX_ACTIVE`) — only the active servers' tools are bound for the LLM; the rest stay catalogued but dormant.
- **Connects LAZILY on a background thread**, so building the chat chain never stalls waiting on a slow server. 60 s connect timeout (override via env `TLAMATINI_EXTERNAL_MCP_CONNECT_TIMEOUT`), a **negative-cache cooldown** so a dead server isn't retried every turn, and a **supervisor** that relists/reconnects servers that came up reporting zero tools.

### Transports (4 connectable, 2 diagnosed-only)

All four connectable transports share a single `_NetworkMcpClientBase` (one MCP handshake) and expose the same public surface; `_make_client` / `_connect` dispatch by the spec's transport:

| Transport | For | Backed by |
|---|---|---|
| `stdio` | a local child process (the original transport) | subprocess |
| `streamable-http` | an already-running HTTP MCP server | `httpx` |
| `sse` | a legacy SSE MCP server | `httpx` |
| `websocket` | an already-running WebSocket MCP server | `websockets` |

`tcp` / `named-pipe` are **detected and diagnosed** (the doctor explains why) but are **NOT yet connectable** — a clear blocker, not a silent failure. Each remote tool is wrapped as a LangChain tool named **`ext__<server>__<tool>`**.

### The 10 LLM-facing supervisor tools

Defined in `external_mcp_manager.py::_SUPERVISOR_TOOL_NAMES`. All return a JSON envelope (they never raise):

| Tool | What it does |
|---|---|
| `external_mcp_status` | current catalog + active set + per-server connection state |
| `external_mcp_reconnect` | force a reconnect of a server (or all) |
| `external_mcp_doctor` | per-server triage (transport, runtime, command-on-PATH, placeholder secrets, blockers, next step) |
| `external_mcp_list_tools` | enumerate the tools a connected server exposes |
| `external_mcp_call` | call one external tool directly |
| `external_mcp_import` | add server(s) to the catalog from a JSON object **OR** a JSON string |
| `external_mcp_set_active` | set the active set (a list **OR** a comma-string), capped at ≤5 |
| `external_mcp_wait` | **BLOCKS** until a slow server is ready (e.g. a first-run Docker image pull) instead of polling-and-giving-up |
| `external_mcp_runtime_status` | are `node`/`npm`/`npx`/`pnpm`/`uv`/`uvx` available, where does each live, and is it Tlamatini's private copy or the system's? |
| `external_mcp_runtime_install` | download the missing manager(s) into Tlamatini's PRIVATE per-user runtime (no admin, no system-PATH change) |

**The two runtime tools exist because most MCP servers are `npx -y <pkg>` / `uvx <pkg>` and a fresh machine has neither.** Normally the LLM needs neither: activating such a server provisions its runtime automatically on the background connect thread (`_ensure_runtime_for_spec`). Reach for them when a server will not spawn, or when the user asks whether Node/Python tooling is installed — and **never tell a user to go install Node before checking**, because Tlamatini installs it herself. See `docs/claude/architecture.md` → *External MCPs* and `recent-fixes.md` (2026-08-15).

These are **force-bound and capability-hinted** for MCP-setup intents (`global_execution_planner._external_mcp_force_names`, `capability_registry._EXTRA_HINTS_BY_TOOL_NAME`), so the LLM reliably reaches for them when the user asks to add/activate/troubleshoot an external MCP. The executor refreshes the `ext__*` tool slice per request via `mcp_agent._refresh_external_mcp_tool_surface`.

> **NOT ACPX tools.** The 10 supervisor tools (and the `ext__*` wrappers) are **NOT** in `agent.acpx.ACPX_TOOL_NAMES` and are **NOT** gated by the ACPX toolbar checkbox. They are only gated by Multi-Turn, exactly like any other unified-agent tool.

### Frontend — "External ▸ MCPs" navbar dialog

A navbar dialog (`static/agent/js/external_mcps_dialog.js` + `css/external_mcps_dialog.css`): a searchable catalog, tick ≤5 to activate, a summary table, and **drag-a-`.json`-anywhere to import** servers (since `v1.83.0` any page, through the file-drop router). Three endpoints (all `@login_required`):

| Endpoint | Method | Role |
|---|---|---|
| `/agent/external_mcps/` | GET | catalog + active set + per-server state |
| `/agent/external_mcps/activate/` | POST | set the active set (≤5) |
| `/agent/external_mcps/import/` | POST | import server(s) from posted JSON |
| `/agent/external_mcps/remove/` | POST | delete server(s) from the catalog (tombstones a shipped default so it is not re-seeded) |
| `/agent/external_mcps/runtime_install/` | POST | install node/npx/uv/uvx into Tlamatini's private runtime (the "Install now" button) |

The `GET` payload also carries a **`runtime`** block (availability + path + `source` for each of the six managers), which the dialog renders as the `.emx-runtime` strip — so a user on a machine with no Node is told *why* an npx server will not start instead of watching a valid row silently fail.

### Bulletproof contract (do NOT weaken)

- **Connects run OFF the chat-build path** (background thread) — a slow or hung server can never delay the answer.
- A **bad / unreachable / unsupported** server degrades to a **catalogued-with-reason** entry (the doctor's blocker/next-step). It never crashes the chain and never hangs the build.
- **Auth**: spec `headers` (e.g. `Bearer …`) + env injection.
- **BOM-tolerant** catalog read (`utf-8-sig`).
- The **command watchdog exempts the live external-MCP child PIDs** (`external_mcp_root_pids`) so its idle-child reaper never kills a healthy MCP server.
- Full design contract: `docs/external_mcp_bulletproof_architecture.md` (consult-on-demand, not auto-imported).
- **⛏️ READ THE SKILL FIRST — `adding-external-mcp`** (`agent/skills_pkg/adding_external_mcp/`; a **HARD-STONED** skill, tracked 2026-08-19 — see CLAUDE.md → *HARD-STONED SKILLS*). It is the authoritative step-by-step runbook for this whole subsystem: catalog import → transport selection → activation (≤5) → runtime provisioning → diagnosis → verification → troubleshooting, with four reference files covering the catalog format, the transports, the failure modes, and the LLM-reflection research behind it. **Read it BEFORE calling `external_mcp_import`, BEFORE editing `external_mcps.json`, and BEFORE activating a server.** It declares `runtime: in-process`, `network: allow`, `db: deny`, writes only `external_mcps.json`, and requires the 10 supervisor tools plus `chat_agent_mcp_doctor`.

### Static triage from chat: the MCP Doctor agent (#78)

The **MCP Doctor** workflow agent (canvas + wrapped `chat_agent_mcp_doctor`) does **STATIC catalog triage with no live connect**: transport, runtime (docker / npx / uvx / python / node / …), command-on-PATH, placeholder-secret detection, blockers, and a next-step. It emits `INI_SECTION_MCP_DOCTOR` (a Parametrizer source) and is captured automatically in the Exec Report. Migrations 0141–0143 seeded the Agent row, the `Chat-Agent-MCP-Doctor` Tool row and the original demo at ID 81. In the current catalog, choose **#41 · Check external MCP connections**. See `docs/claude/agents.md` (MCP Doctor entry).

### Contrast: External MCPs vs the other MCP-ish surfaces

| Surface | What it is | Wiring |
|---|---|---|
| **External MCPs (this)** | Universal client — use ANY external MCP server from a JSON catalog | `external_mcp_manager.py` + `external_mcp_defaults.py` + `runtime_provisioner.py` + sanitized/preserved `external_mcps.json` + 10 supervisor tools + the `ext__*` wrappers; **no** `factory.py` / `Mcp`-row / `@tool` edits |
| **The two `Mcp`-model checkboxes** | The built-in context providers `System-Metrics` / `Files-Search` that inject `system_context` / `files_context` **before** the chain answers | `Mcp` rows + hardcoded `factory.py` recognition + the hardcoded two-checkbox UI |
| **ACPX** | Spawns external **coding-agent CLIs** (claude / codex / gemini / …) as child processes, brokered as the 12 `acp_*` tools | `agent/acpx/*`; gated by the **ACPX** toolbar checkbox |
| **Per-agent inline MCP clients** (STM32er / Kalier) | A single pool agent drives ONE specific external MCP server via a stdlib-only inline client | inline in `agents/<name>/<name>.py`; no `factory.py` / `Mcp` rows |

---

## ACPX-Skills admin menu (navbar dropdown)

The chat navbar has a dedicated **ACPX-Skills** dropdown (between **Agents** and **Config**) that admins every SKILL.md package under `agent/skills_pkg/`. Four entries:

| Entry | Backing endpoint | What it does |
|---|---|---|
| **Browse Skills** | `GET /agent/skills/` + `GET /agent/skills/<name>/` | List + detail pane with frontmatter, requires, inputs/outputs, permissions, body. Search/filter included. |
| **Configure Skills** | WebSocket `set-skills` (mirrors `set-mcps` / `set-agents`) | Checkbox grid toggling `Skill.enabled` per row. Payload encoding: comma-separated `name=description=true/false`. |
| **Diagnostics** | `GET /agent/skills/_/diagnostics/` | Cross-checks every skill's `requires_tools` / `requires_mcps` against disabled `Tool` / `Mcp` rows; flags `runtime: acpx` skills whose `acpx_agent` isn't a known `AcpAgent`; surfaces orphan DB rows. |
| **Reload Registry** | `POST /agent/skills/_/reload/` | Re-runs `agent.acpx.service.boot_skills()` — re-scans `skills_pkg/`, refreshes Skill rows, prunes deleted ones. No server restart needed. |

### Persistence shape — minimal by design

The DB stays at "enumeration + enable/disable" only (mirrors `Tool` / `Mcp` / `Agent`). No per-user overrides of permissions, budgets, or descriptions live in the DB — the SKILL.md frontmatter on disk is the only source of truth. The pre-existing `Skill` model (created in migration `0071_acpx_skills.py`) has vestigial cache fields (`frontmatter_json`, `body_sha256`) that `boot_skills()` keeps in sync, but the admin UI deliberately ignores them and reads fresh from `skill_registry`.

### Tool-surface gating

When `Skill.enabled = False`:
- `list_skills` (`agent/acpx/tools.py`) filters the row out of its output.
- `invoke_skill` returns `{"ok": false, "code": "SKILL_DISABLED"}`.

Implemented via `_disabled_skill_names()` in `agent/acpx/tools.py` — fails open (empty set on any DB exception) so a broken admin layer never silently hides skills.

### WebSocket wiring (mirrors Mcps / Agents / Tools)

- `consumers.AgentConsumer.skill_establishment()` sends one `type: 'skill'` system message per skill on connect (both rebuild and session-restore paths).
- The frontend (`agent_page_chat.js`) catches those and pushes into the module-level `skills = []` array (declared in `agent_page_state.js`).
- The Configure dialog (`skills_dialog.js::preRenderSkillsConfigureDialog`) reads from that array; Continue dispatches `set-skills` via `sendChatSocketMessage`.
- Backend `set-skills` handler in `consumers.receive()` parses the payload and calls `save_skill(name, enabled)` which touches only `Skill.enabled` (other fields owned by `boot_skills()`).

### Files

| Path | Role |
|---|---|
| `agent/views.py` (`list_skills_view`, `skill_detail_view`, `reload_skills_view`, `skills_diagnostics_view`) | HTTP endpoints |
| `agent/urls.py` | Routes: `/agent/skills/`, `/agent/skills/<name>/`, `/agent/skills/_/reload/`, `/agent/skills/_/diagnostics/` |
| `agent/consumers.py` (`skill_establishment`, `get_all_skills`, `save_skill`, `set-skills` handler) | WebSocket layer |
| `agent/acpx/tools.py` (`_disabled_skill_names`) | Tool-surface gating |
| `agent/templates/agent/agent_page.html` | Navbar dropdown + 3 dialog containers + asset includes |
| `agent/static/agent/js/skills_dialog.js` | jQuery-UI dialogs (Configure / Browse / Diagnostics / Reload) |
| `agent/static/agent/js/agent_page_init.js` | `OpenSkillsXyzDialog` + `ReloadSkillRegistry` entry points |
| `agent/static/agent/js/agent_page_chat.js` | `type: 'skill'` system-message handler |
| `agent/static/agent/js/agent_page_state.js` | `let skills = []` global |
| `agent/static/agent/css/skills_dialog.css` | Styling |
| `agent/tests.py` (`SkillsAdminEndpointTests`, `SkillsToolSurfaceGatingTests`, `SkillsNavbarTemplateContractTests`) | 14 regression tests |

## Desktop control and flow contracts — 2026-09-15

Mouser now resolves explicit physical, window and screenshot coordinates; Keyboarder binds Unicode/key delivery to a verified window; Shoter publishes capture geometry. `input_sent` is delivery evidence, not application success, and a failed or interrupted input segment must be observed before replay.

Parametrizer derives its parser registry from current contracts and validates complete typed mappings. FlowCreator selects from all 93 installed agents and validates the generated graph before publishing; FlowHypervisor separates execution, kill and observation relationships and uses current desktop receipts/timing. GUI-Manager remains design only.

See [configuration, examples and limitations](../desktop-input-and-flow-contracts.md), the [complete generated coverage inventory](../agent-coverage.md), and the [GUI-Manager design](../GUI-Manager-design.md).

## Native LaTeXer styles — 2026-09-15

The 30-style LaTeXer extension belongs to the existing native workflow agent and wrapped `chat_agent_latexer` tool. The root stdio connector discovers it as `latexer` from the same template. Do not add an external MCP catalogue entry or server to expose styles. `list_styles` is a new action, not a new tool or agent; it returns the catalogue without TeX. Compilation continues through installed engines.

When changing this surface, keep `config.yaml`, the wrapped description, frontend config mapping, structured contract and promoted result keys aligned. The added result fields are `style`, `style_family`, `style_mode`, `style_count`. Keep all three design helper modules beside `latexer.py` in copied pools. [Parameters and examples](../../Tlamatini/agent/agents/latexer/STYLES.md); [connector usage](../../TLAMATINI_MCP.md#latexer-discover-and-apply-styles).

## PPTXer visual presets through existing tools — 2026-09-15

PPTXer uses its existing wrapped `chat_agent_pptxer` and configuration-derived external `pptxer` tool. Set `nuance` to one of the 12 added styles; 36 named treatments are available overall, with 17 font pairings. Empty `nuance` retains automatic content classification. Preserve the existing action/configuration schema and output fields when binding tools. `created_with_findings`, `layout_clean`, `ground_truth`, and audit confidence determine how to describe a generated deck. [Usage and verification](../../Tlamatini/agent/agents/pptxer/STYLES.md); [external connector example](../../TLAMATINI_MCP.md#pptxer-create-and-verify-styled-slides).

## Image/video error reporting and recovery (2026-09-26)

Image/video model failures accumulate in one shared, themed, non-modal fatal-error dialog with an audible notification. Tlamatini keeps running: preserve its retry/tactic ladder, cancellation controls and configured flow recovery routes. Keep the configured model identities; never report a surviving observer or raw concatenation as successful analysis. Dismiss hides the dialog while retaining its history; new failures reopen it. See [the shared behavior and verification contract](../visual-analysis-errors.md).
