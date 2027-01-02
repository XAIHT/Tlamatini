---
description: How to create a new Tlamatini agent
---

# Creating a New Agent in Tlamatini

> Latest released version: **[v2.5.3](../../../docs/changes/2027-01-02-v2.5.3.md)**.


Step-by-step guide for a new workflow agent. Follow all 9 steps in order. Replace `<agent_name>` (lowercase, underscored, e.g. `shoter`) and `<AgentName>` (PascalCase, e.g. `Shoter`) throughout.

> **Reference implementations** — read these first:
> - Simple agent with outputs: `agent/agents/shoter/shoter.py` + `config.yaml`
> - Source-log monitor: use a current short-lived agent such as `agent/agents/telegrammer/telegrammer.py` as the scaffolding reference, not the retired Telegramer path.
> - No downstream: `agent/agents/emailer/emailer.py`
> - Inline-mirrored Tlamatini runtime (ACPX): `agent/agents/acpxer/acpxer.py`. Pool subprocesses have no `sys.path` back into `agent.*`, so anything needing Tlamatini runtime mechanics must be ported inline, not imported.

## Worked example · post-quantum file operations

Use the [six Kyber templates](../../../docs/post-quantum-agents.md) as an example of independent, short-lived agents sharing one portable helper. Each has a script, typed YAML, a connection endpoint, a palette entry, a chat wrapper and a safe prompt. The checked-in helper in `agents/kyberkeygen/pqc_backend.py` is copied to its five siblings by `scripts/sync_pqc_backend.py`. Run it with `--check` to detect drift. Keep `KyberKeyGen` and legacy `LegacyBufferKeys` distinct throughout discovery, wiring and flow export.

Each template emits one complete section with 17 fields, including on failure. Map `public_key_path` to `recipient_public_key_path` for ML-KEM-1024 encryption. Route only a matching ML-DSA-87 `private_key_ref` to `KyberSigner`. For `KyberVerifSign`, branch on `signature_valid` and check trust separately. Agent completion alone cannot establish either result.

Migration `0227_post_quantum_agents.py` seeds the Agent, Tool and Prompt rows together. Preserve existing settings, leave new rows off when Compact mode is active, and append prompts without renumbering. Verify `scripts/run_pqc_regressions.py` and `node --test Tests/test_pqc_frontend.cjs` in a visible console. Add the headed panel and chat checks before reporting UI evidence.

## Common Pitfalls (read first)

1. **Naming drift** — register the exact display name in `agent/services/agent_paths.py::display_name_from_agent_type` first. Boot repopulates the Agent table from the templates. Match the migration, `chat_agent_registry.display_name`, CSS selectors, connectors and Flow-Generator keys to that identity.
2. **Empty-string overwrites of template defaults** — `save_agent_config_view` **deep-merges** posted JSON over the template's `config.yaml`. Writing `config.my_field = ''` (connection update, flow generator, canvas dialog) **destroys** the default. Always omit-if-empty. The Flow-Generator enforces this via a `set(key, value)` helper (Step 7.7).
3. **Pool-name cardinal mismatch** — pool folders are `<base>_<N>` (e.g. `executer_2`). Emitting bare `"executer"` into `target_agents` makes the Starter fail on first hop. Underscores, not hyphens.
4. **Forgetting `_IS_REANIMATED`** — without the marker, the log truncates on every resume. Add the marker **before** `logging.basicConfig(...)`.
5. **Concurrency guard on looping flows** — if your agent starts downstream agents, call `wait_for_agents_to_stop(target_agents)` **before** the `start_agent(...)` loop, or re-entrant loops spawn duplicates.
6. **Missing Exec Report row** — Step 7.6 covers every wrapped agent, including read-only verification. Check registry discovery and `_MANAGEMENT_TOOLS` first. `_EXEC_REPORT_TOOLS` supplies optional styling.
7. **Flow-Generator `_mapToolArgsToAgentConfig` miss** — if the LLM can launch your agent (Step 7.5) but you skip Step 7.7, the generated `.flw` node has no config fields set and the runtime silently uses template defaults.
8. **6 JS edit locations** — `acp-canvas-core.js` touches connections in 6 separate places. Missing any one breaks creation, removal, undo, redo, or `.flw` load.
9. **CSS gradient duplicated in JS** — never type a gradient string inside `populateAgentsList()`. Use `applyAgentToolIconStyle()` so the sidebar icon inherits from CSS.
10. **Importing `agent.*` from a pool subprocess** — `ModuleNotFoundError` at runtime. Port the needed ~100-200 lines inline instead. See `acpxer.py`.
11. **Temp / Templates outside Tlamatini** — an agent that writes temp files to `C:\Temp` / `%TEMP%` / a bare `tempfile.gettempdir()`, or scaffolds a project dir to an arbitrary location, violates the directory policy. Temp → `<app>/Temp` (`TLAMATINI_TEMP`); scaffolded project/template dirs → `<app>/Templates` (`TLAMATINI_TEMPLATES`) unless the user gives a path. Since v1.48.13, Mover/Deleter empty, relative, and legacy `C:/Temp/...` scratch paths must re-root under app Temp, explicit absolute user paths remain authoritative, and deletion scope must never widen. See Step 1b and `agent/path_guard.py` / `prompt.pmt` Rules 15/16.
12. **A DEFAULT THAT IS REALLY A MODE SWITCH — use the sentinel already in the file, do not add a second flag (learned on Whisperer's sound gate, 2026-09-11).** When an agent must tell *"the user said nothing about this"* from *"the user asked for exactly this value"*, a plain default cannot: `record_seconds: 30` and a user who said "thirty seconds" are indistinguishable. Reach for the **`0` = auto** sentinel the config already uses elsewhere (`sample_rate: 0` = the native rate) rather than inventing a parallel boolean, which gives you two knobs that can contradict each other. Then keep an explicit override (`silence_gate: auto|on|off`) for the operator who wants to force either mode.
13. **⚠️ CHANGING A DEFAULT IS NOT DONE UNTIL THE LLM-FACING TEXT CHANGES TOO — this is the single easiest way to ship an invisible feature.** `chat_agent_registry`'s `purpose` / `example_request` is what Tlamatini actually reads. Whisperer's said *"records record_seconds (default 30)"* and its example opened with *"Transcribe 5 seconds…"*; had those stayed, the model would have kept volunteering a duration out of habit, the new gate would never have fired once, and the whole change would have been **invisible while looking like it worked**. Rewrite that text in the SAME pass, say plainly what the model must NOT pass, and **pin the sentence with a test** so it cannot drift back (`test_tool_description_tells_the_model_not_to_volunteer_a_duration`).
14. **Report what HAPPENED, not what was REQUESTED.** Whisperer's `duration_seconds` echoed the requested `record_seconds`; the moment the length became condition-driven that field was a lie. If a result field can differ from its input, compute it from the artefact (the captured array, the file on disk), and add `stop_reason` / `capture_mode`-style fields so a downstream Forker can branch on WHY it ended. New `INI_SECTION` fields are **APPENDED, never renamed** (keep `agent_contracts._PARAMETRIZER_OUTPUT_FIELDS` in step in the same commit).
15. **A test that fails for a reason unrelated to your change is usually TEST ORDER.** Adding one test to a `SimpleTestCase` class (which Django runs FIRST) moved the first import of the Whisperer module and broke three tests that had passed for months — their visibility depended on whether the agent's module-level `logging.basicConfig(level=INFO)` happened to run before Django configured logging. Fix the harness (force + restore the level in the capture helper), never the assertion.
16. **Generated binary artefacts inside a context-loaded folder** — if your agent writes compiled output, images, archives or model blobs into a directory the user may load as RAG context, that is fine: `agent/rag/binary_guard.py` screens files by content and drops binary ones from the embedding chain automatically, logging each omission with the `--- [BINARY-GUARD]` prefix in `tlamatini.log`. Do NOT write your own binary check into the agent, and do NOT assume a binary artefact will be embedded. If your agent produces a *text* artefact with an unusual extension that you want loadable, tell the user about `binary_detection_force_text_extensions` (it always beats the built-in denylist). See `docs/claude/architecture.md` → *Binary-content guard for context loading*.
17. **Compact mode gates your wrapped tool (2026-10-02)** — while the chat toolbar's **Compact mode** box is ON, `tools.get_mcp_tools()` reads a gate with NO row as DISABLED (outside Compact a missing row fails open), so a wrapped `chat_agent_<name>` whose `Chat-Agent-<AgentName>` Tool row was never seeded (Step 7.5) is invisible to the model, and a NEW agent's Agent row starts UNTICKED while Compact is ON. The two rows are chained: ticking or unticking the agent in Configure Agents does the same to its `Chat-Agent-<AgentName>` Tool row, and vice versa (`compact_mode._link_rows`, matched through `spec.display_name` ↔ `spec.tool_description` — one more reason both must equal the DB rows exactly); while Compact is ON, ticking an agent also ticks `Chat-Agent-Run-Wait` / `Chat-Agent-Run-Status`; and the change applies at once, with no restart. The wrapper needs no gate code: `tools.tool_gate_table()` adds every `WRAPPED_CHAT_AGENT_SPECS` entry on its own. Only a NEW built-in DIRECT `@tool` must be added to `tool_gate_table()` by hand — it is the ONE gate list that binding, Compact mode and the Configure dialogs' per-row prices all read.
18. **`agents_descriptions.md` is the canvas tooltip, not just documentation (2026-10-19).** `views._load_agent_purpose_map()` parses the `## Workflow Agents` tables of that file and the canvas shows each `| **Name** | Description |` cell as the sidebar tooltip and the Description dialog. An agent without a row has a tile with no purpose text (Terminater shipped without one and a visible check caught it). Add the row in the same pass as the migration; the README table below is only the legacy fallback.
19. **A hub-backed agent needs the frozen layout proven, not assumed (2026-10-19).** If the agent has a service in the Django process (Terminater's terminal hub), keep its engine files as flat stdlib-only siblings loaded by path, name the hub/consumer/views and a `check_<agent>` command in `build.py` (`_FROZEN_*_MODULES` and `--hidden-import`), run that command inside the frozen app and refuse to package when it fails. See `docs/terminater.md` and the `tlamatini-agent-creation` skill.
20. **An agent that takes steps or works another program needs two more proofs (2026-12-29).** Parametrizer in both directions: text from another agent must stay text, so a line break or a `;` inside a value never starts another step (`ParametrizerTests` in `test_tlachihuani_controller_agent.py`). And a release check that stays away from the program installed on the computer that builds: `check_tlachihuani_controller` stopped a real build on 30 December 2026 because it reached the installed Tlachihuani.
21. **An agent that runs a program uses the shared limits (2026-12-31).** Take one of the three general entries in `config.json` (`command_timeout_seconds`, `quick_task_timeout_seconds`, `long_task_timeout_seconds`) and never add an entry for your agent. Copy the block between the `SHARED TIME LIMIT HELPERS` markers from a sibling and run the program with `_run_bounded`: on Windows, `subprocess.run(timeout=…)` leaves the children open. Give the agent its own optional value in `config.yaml` (`null` = the general entry), and add it to `test_shared_time_limits.py` and `test_valid_long_run_tests.py`. The block never stops a program that is still working: it needs the limit and 3 minutes without work, and a value set on the agent is exact. Never add a timer of your own that can end valid work: for a model, a page or an application, count only silence. If it runs the user's own script, set `runs_a_script=True` in its `ChatWrappedAgentSpec`, start the script with `_script_environment()`, and read the result before you look at the clock.

---

## Step 1 · Backend: Agent Directory and Script

Create `agent/agents/<agent_name>/<agent_name>.py` + `config.yaml`.

### 1a. `config.yaml`

```yaml
# <AgentName> Agent Configuration
my_param: "default_value"

# Connection fields — include ONLY the ones that apply:
source_agents: []       # If this agent monitors upstream logs
target_agents: []       # If this agent starts downstream agents
# output_agents: []     # ONLY for Stopper/Ender/Cleaner (canvas wiring, NOT for starting)
```

**Connection-field rules:**
- Starts downstream → `target_agents: []`
- Monitors upstream logs → `source_agents: []`
- Stopper/Cleaner-style (no downstream) → `output_agents: []` instead of `target_agents`
- **Ender** is special: `target_agents` = agents to KILL, `output_agents` = Cleaners to launch after, `source_agents` = graphical only. On resolve, Ender deletes the target's `reanim*` files.
- OR/AND gates use `source_agent_1`, `source_agent_2` (scalars).
- Asker/Forker use `target_agents_a`, `target_agents_b`.

### 1b. `<agent_name>.py`

**Copy the full boilerplate from `agent/agents/shoter/shoter.py`** — module preamble, all helpers (`load_config`, `get_python_command`, `get_user_python_home`, `get_agent_env`, `get_pool_path`, `get_agent_directory`, `get_agent_script_path`, `is_agent_running`, `wait_for_agents_to_stop`, `start_agent`, `write_pid_file`, `remove_pid_file`), and the `main()` shape. Do not modify the helpers.

Critical requirements (do not skip any):
- `os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'` MUST be the first statement after `import os, sys`.
- Log file name MUST be `{directory_name}.log` (the canvas reads this).
- `_IS_REANIMATED` (see Reanimation below) MUST be set **before** `logging.basicConfig(...)`.
- PID file written immediately, removed in a `finally` block.
- Concurrency guard: if `target_agents`, call `wait_for_agents_to_stop(target_agents)` **before** the `start_agent` loop.
- If the agent persists restart state (offsets, counters, checkpoints), name those files `reanim*` so Ender can reset them on shutdown.
- **Temp/Templates directory policy (2026-06-02).** If the agent creates **temporary** files, write them under `<app>/Temp`, never `C:\Temp` / `%TEMP%` / a bare `tempfile.gettempdir()`. The parent exports `TLAMATINI_TEMP` + `TEMP`/`TMP` and pins `tempfile.tempdir`, all inherited by the pool, so `tempfile.*` already lands correctly — but for standalone correctness copy the module-top guard from `executer.py` verbatim: `if (os.environ.get('TLAMATINI_TEMP') or '').strip(): import tempfile as _tlt_tempfile; _tlt_tempfile.tempdir = os.environ['TLAMATINI_TEMP'].strip(); …` (keep it an `if`-block, NOT a top-level `def`, so it sits above the imports without tripping ruff **E402**). If the agent **scaffolds a project/template directory** (firmware/engine style — STM32er/ESP32er/Arduiner/Unrealer), default its parent to `<app>/Templates` (`TLAMATINI_TEMPLATES`) unless the user supplies a path. Resolvers: `agent/path_guard.py` (`get_app_temp_root` / `get_app_templates_root`). LLM-facing: `prompt.pmt` Rules 15/16.

The agent's `main()` skeleton:

```python
def main():
    config = load_config()
    write_pid_file()
    try:
        if _IS_REANIMATED:
            logging.info(f"🔄 {CURRENT_DIR_NAME} REANIMATED (resuming from pause)")
            logging.info("=" * 60)
        target_agents = config.get('target_agents', [])
        logging.info("🚀 <AGENT_NAME> AGENT STARTED")

        # ===== YOUR CORE LOGIC HERE =====

        if target_agents:
            wait_for_agents_to_stop(target_agents)
            for target in target_agents:
                start_agent(target)
        logging.info("🏁 <AgentName> agent finished.")
    finally:
        time.sleep(0.4)  # Keep LED green briefly
        remove_pid_file()
    sys.exit(0)
```

### Reanimation Support

Two lifecycle modes:
- **Fresh start**: no `AGENT_REANIMATED` env var → log truncated → `"STARTED"` → reanim files ignored (Ender cleaned them).
- **Reanimation** (pause/resume): `AGENT_REANIMATED=1` → log NOT truncated → `"REANIMATED"` → reanim files restore state.
- `paused_agents.reanim` in the pool dir tracks who was running when paused.

**Detection (required, every agent)** — right after `LOG_FILE_PATH` is set, **before** `logging.basicConfig(...)`:

```python
_IS_REANIMATED = os.environ.get('AGENT_REANIMATED') == '1'
if not _IS_REANIMATED:
    open(LOG_FILE_PATH, 'w').close()
```

**Offset persistence (only agents that poll source logs)** — track offsets in `reanim.pos` (or `reanim_<source>.pos` per source):

```python
REANIM_FILE = "reanim.pos"
def save_reanim_offset(offset):
    with open(REANIM_FILE, 'w') as f: f.write(str(offset))
def get_reanim_offset(log_file_path):
    if os.path.exists(REANIM_FILE):
        with open(REANIM_FILE, 'r') as f: return int(f.read().strip())
    return 0
```

Load at startup, call `save_reanim_offset(offset)` after each read.

### Structured Output Sections (REQUIRED if Parametrizer consumes the output)

Use the unified section format — the only format Parametrizer parses:

```
INI_SECTION_<AGENT_TYPE><<<
field1: value1
field2: value2

multi-line body content (becomes 'response_body')
>>>END_SECTION_<AGENT_TYPE>
```

Rules:
1. `<AGENT_TYPE>` = UPPERCASE base name (`APIRER`, `CRAWLER`, `GOOGLER`).
2. KV header before the first blank line (split on first `: `).
3. Body after first blank line → stored as `response_body`. Arbitrary size, multi-line.
4. No blank line = no body (KV only).
5. **Single atomic `logging.info()` call per section** — never split, concurrent writes can interleave and corrupt.
5b. **⚠️ `status:` IS LOAD-BEARING — it decides the Exec-Report colour.** `agent/agent_verdict.py` parses this block and **the value you write here OUTRANKS the process exit code**. The vocabulary is CLOSED: select exactly one literal already present in `DIAGNOSTIC_COMPLETED_STATUSES`, `WORK_COMPLETED_STATUSES`, `WORK_DEGRADED_STATUSES`, `WORK_NOT_DONE_STATUSES`, or `AGENT_ERROR_STATUSES`; if a genuinely new semantic token is required, add it to exactly one shared set and extend the guard test. Diagnostics that completed (`invalid`, `findings`, `no_matches`, `listed`) and intact work (`ok`, `created`, `sent`) are green; compromised deliverables (`compiled_with_errors`, `tokens_only`, `partial`), work not done (`refused`, `not_found`, `timeout`), and malfunctions (`error`, `failed`) are red. **Never place a numeric return code in `status:`** — emit `returncode: <int>`, `success: <bool>`, and a semantic status token. A read-only agent must exit **0** even when it finds problems; only an action that failed to deliver may exit non-zero. `agent/test_status_vocabulary.py` rejects unknown literals and numeric-status interpolation. Full rule order: `docs/claude/exec-report.md` → *Success/failure classification*.
5c. **⚠️ Nothing done? Say `NOTHING DONE: <reason>` (v2.3.2).** An agent that exits 0 without doing the work must log one line with those words, or the cause as an ERROR; without a `status:` its row would be green. Log as an ERROR only what made the work fail: an attempt that a later one repairs is a WARNING.
6. N results = N separate sections.

```python
logging.info(
    f"INI_SECTION_MY_AGENT<<<\n"
    f"url: {url}\n"
    f"status: {status_code}\n"
    f"\n"
    f"{response_content}\n"
    f">>>END_SECTION_MY_AGENT"
)
```

**Register in 3 places:**
1. `parametrizer.py` derives `SECTION_AGENT_TYPES` from the installed flow catalog; do not add a separate hardcoded producer list.
2. `agent_contracts.py` → add the field tuple to `_PARAMETRIZER_OUTPUT_FIELDS` (KV header fields + `response_body` if present). **⚠️ 2026-08-23: do NOT hand-edit `views.PARAMETRIZER_SOURCE_OUTPUT_FIELDS` — it is DERIVED from that registry (`= get_parametrizer_source_fields()`).**
3. Run `python scripts/update_flow_catalog.py`, then its `--check` mode in the visible foreground console; update the **Supported Source Agents** table in `README.md` and verify parser, mapping and deployed-catalog coverage.

---

## Step 2 · Backend: Django View for Connection Updates

### 2a. Add to `agent/views.py` (copy `update_shoter_connection_view`):

```python
@csrf_exempt
@require_POST
def update_<agent_name>_connection_view(request, agent_name):
    """Update a <AgentName> agent's config.yaml on canvas connect/disconnect."""
    try:
        data = json.loads(request.body.decode('utf-8'))
        target_agent = data.get('target_agent')
        action = data.get('action', 'add')
        connection_type = data.get('type', 'target')  # 'source' | 'target'
        if not target_agent:
            return HttpResponse(json.dumps({"success": False, "message": "Missing target_agent"}),
                                content_type='application/json', status=400)

        # agent-N → agent_N
        parts = agent_name.split('-')
        cardinal = parts.pop() if parts[-1].isdigit() else None
        base = "_".join(parts)
        pool_name = f"{base}_{cardinal}" if cardinal else base
        if '..' in pool_name or '/' in pool_name or '\\' in pool_name:
            return HttpResponse(json.dumps({"success": False, "message": "Invalid agent name"}),
                                content_type='application/json', status=400)

        config_path = os.path.join(get_pool_path(request), pool_name, 'config.yaml')
        if not os.path.exists(config_path):
            return HttpResponse(json.dumps({"success": False, "message": f"Config not found: {config_path}"}),
                                content_type='application/json', status=404)
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f) or {}

        # Target → pool name
        tparts = target_agent.split('-')
        tcard = tparts.pop() if tparts[-1].isdigit() else None
        tbase = "_".join(tparts)
        target_pool = f"{tbase}_{tcard}" if tcard else tbase

        list_name = 'source_agents' if connection_type == 'source' else 'target_agents'
        if not isinstance(config.get(list_name), list):
            config[list_name] = []
        if action == 'add' and target_pool not in config[list_name]:
            config[list_name].append(target_pool)
        elif action == 'remove' and target_pool in config[list_name]:
            config[list_name].remove(target_pool)

        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
        return HttpResponse(json.dumps({"success": True, "message": f"{action} {target_pool} in {list_name}"}),
                            content_type='application/json')
    except Exception as e:
        return HttpResponse(json.dumps({"error": str(e)}), content_type='application/json', status=500)
```

### 2b. Register URL in `agent/urls.py`:

```python
path('update_<agent_name>_connection/<str:agent_name>/', views.update_<agent_name>_connection_view, name='update_<agent_name>_connection'),
```

---

## Step 3 · Backend: Database Migration

Create `agent/migrations/<NNNN>_add_<agent_name>.py` after inspecting the current edition’s graph. Depend on all current leaves for the agent app. Allocate database IDs from existing rows independently of the migration number.

```python
from django.db import migrations

def add_<agent_name>_agent(apps, schema_editor):
    Agent = apps.get_model('agent', 'Agent')
    if Agent.objects.filter(agentDescription='<AgentName>').exists():
        return
    compact = apps.get_model('agent', 'CompactState').objects.filter(pk=1, active=True).exists()
    next_id = (Agent.objects.order_by('-idAgent').values_list('idAgent', flat=True).first() or 0) + 1
    Agent.objects.create(idAgent=next_id, agentName=f'agent-{next_id}',
                         agentDescription='<AgentName>', agentContent='false' if compact else 'true')

def remove_<agent_name>_agent(apps, schema_editor):
    apps.get_model('agent', 'Agent').objects.filter(agentDescription='<AgentName>').delete()

class Migration(migrations.Migration):
    dependencies = [('agent', '<previous_migration_name>')]
    operations = [migrations.RunPython(add_<agent_name>_agent, remove_<agent_name>_agent)]
```

`agentDescription` carries the exact display name resolved by `display_name_from_agent_type`. See Naming Convention.

Run `python Tlamatini/manage.py migrate`.

---

## CRITICAL: Agent Naming Convention

> ### ⛔ READ THIS FIRST (corrected 2026-07-26) — the migration does NOT decide the name
>
> `agent/apps.py::AgentConfig.ready()` runs **`Agent.objects.all().delete()` on EVERY server start** and re-seeds the table from the `agents/` folder listing. Your migration's `agentDescription` is therefore **overwritten on the next launch**. The boot resolver `_canonical_agent_display_name()` reads **`agent/services/agent_paths.py::display_name_from_agent_type`** — so:
>
> **YOU MUST add `"<agent_dir>": "<Exact Display Name>"` to that `overrides` map**, or your agent is named by `str.title()` and ships mangled (this is exactly how PDFer became "Pdfer", plus Sqler / Ssher / Esp32Er / Videoplayer / Flowcreator … and how LaTeXer would ship as "Latexer" without its override). Seed the migration with the same exact string anyway — it is what a fresh DB shows before the first boot.
>
> **HYPHEN vs SPACE IS FUNCTIONAL.** `acp-canvas-core.js` compares `targetAgentName.toLowerCase()` **without collapsing spaces**. If your agent's connection handler only tests a hyphenated literal (`file-creator`, `video-analyzer`, `monitor-log`, …), a SPACED display name matches nothing and **the canvas connection is silently never saved** — no error anywhere. Match the literal your JS actually tests (Step 5b).
>
> **CHANGE BOTH SIDES AT ONCE.** `chat_agent_registry.display_name` keys the per-agent enable gate `agent_<display>_status`. It fails open, so renaming only one side quietly breaks the *Configure Agents* checkbox instead of erroring. Both are pinned by `agent/test_agent_display_names.py` — run it after any naming change.
>
> **TWO FRONTEND SURFACES ALSO CARRY THE NAME VERBATIM:** `agentic_control_panel.css` → `.agent-tool-item[data-content="<Display>"]` (CSS attribute values are **case-sensitive**) and `agent_page_chat.js::_agentPurpose` → `{'<Display>': 'purpose'}` (a stale key gives the generated `.flw` node an empty `agentPurpose`). Both are pinned by the same test file. **After editing either, run `python manage.py collectstatic --noinput`** — the collected `staticfiles/` copies are what actually get served.

`agentDescription` (e.g. `"Shoter"`, `"Monitor-Log"`, `"Monitor Netstat"`, `"NetSpeed-Calculator"`) gets transformed three different ways in three contexts. Mixing them breaks colors, connections, or sidebar icons.

| Context | Transform | `"Monitor Netstat"` | `"Shoter"` |
|---|---|---|---|
| CSS classMap key | `name.toLowerCase().replace(/\s+/g, '-')` | `'monitor-netstat'` | `'shoter'` |
| Sidebar visual resolver | same as classMap via `getAgentTypeClass()` / `applyAgentToolIconStyle()` | `'monitor-netstat'` | `'shoter'` |
| Connection handlers | `name.toLowerCase()` (keeps spaces) | `'monitor netstat'` | `'shoter'` |

Single-word agents: all 3 forms identical. Multi-word agents: classMap/sidebar use **hyphens**, connection code uses **spaces**.

### Sidebar Color Rule — never duplicate gradients in JS

```javascript
const iconDiv = document.createElement('div');
iconDiv.classList.add('agent-tool-icon');
applyAgentToolIconStyle(iconDiv, description);   // ✅ inherits from canvas CSS
```

NOT:
```javascript
else if (lowerDesc === 'monitor netstat') iconDiv.style.background = 'linear-gradient(...)';   // ❌ drift
```

---

## Step 4 · Frontend: CSS Styling

Edit `agent/static/agent/css/agentic_control_panel.css`.

### 4a. Pick a UNIQUE 4-color gradient

`0%, 33%, 66%, 100%`, visually distinct from every existing agent. Scan the file first for collisions. Sidebar icons inherit through `applyAgentToolIconStyle()` — define the gradient once, here only.

### 4b. Add the rules

```css
/* <AgentName> Agent */
.canvas-item.<css_class_name> {
    background-color: #<color1>;
    background: linear-gradient(135deg, #<c1> 0%, #<c2> 33%, #<c3> 66%, #<c4> 100%);
    color: white;
    font-size: smaller;
}
.canvas-item.<css_class_name>:hover {
    background: linear-gradient(135deg, #<c1_light> 0%, #<c2_light> 33%, #<c3_light> 66%, #<c4_light> 100%);
    box-shadow: 0 6px 15px rgba(<r>, <g>, <b>, 0.5);
}
```

### 4c. Verify visual parity

Gradient must exist in **CSS only**. Sidebar resolves through `applyAgentToolIconStyle()`. After implementation, manually confirm sidebar icon matches the deployed canvas node, both for newly dragged and `.flw`-loaded diagrams.

---

## Step 5 · Frontend: JavaScript Integration

Four files. The two pitfalls are **using the wrong name form** (table above) and **duplicating the CSS gradient**.

### 5a. `acp-agent-connectors.js` — fetch connector

```javascript
async function update<AgentName>Connection(agentId, targetAgentId, action, type = 'target') {
    try {
        const response = await fetch(`/agent/update_<agent_name>_connection/${agentId}/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', ...getHeaders() },
            credentials: 'same-origin',
            body: JSON.stringify({ target_agent: targetAgentId, action, type })
        });
        if (!response.ok) {
            console.error(`--- Failed to update <AgentName> ${agentId}:`, response.statusText);
        }
    } catch (error) {
        console.error(`--- Error updating <AgentName> ${agentId}:`, error);
    }
}
```

### 5b. `acp-canvas-core.js` — 6 locations

1. **`applyAgentTypeClass()` classMap** (~line 364 as of 2026-09-25 — search by name, line numbers drift) — KEY is the **hyphenated** form:
   ```javascript
   'shoter': 'shoter-agent',
   'monitor-netstat': 'monitor-netstat-agent',
   ```
2. **`AGENTS_NEVER_START_OTHERS`** (~line 396) — hyphenated form if the agent does NOT start downstream.
3. **`populateAgentsList()`** (~line 1241; it also wires the sidebar's agent search box — nothing to add for it) — keep the shared helper; do NOT add a per-agent gradient branch:
   ```javascript
   applyAgentToolIconStyle(iconDiv, description);
   ```
4. **`removeConnection()`** (~line 897) — exact lowercased display name:
   ```javascript
   if (targetAgentName.toLowerCase() === 'netspeed-calculator') updateNetSpeedCalculatorConnection(targetId, sourceId, 'remove', 'source');
   if (sourceAgentName.toLowerCase() === 'netspeed-calculator') updateNetSpeedCalculatorConnection(sourceId, targetId, 'remove', 'target');
   ```
5. **`removeConnectionsFor()`** (~line 1058) — the same lowercased display name, with deletion guards (`!targetBeingDeleted` / `!sourceBeingDeleted`).
6. **mouseup handler** (~line 1451 — the `window` mouseup in `initCanvasEvents()` that completes a connection, NOT the drag-end mouseup in `makeDraggable()`) — the same lowercased display name, `'add'` instead of `'remove'`.

> ⚠️ **Zoom and the edit lock (2026-09-25).** The canvas now zooms (CSS `zoom` on `#canvas-content`, `ACP.zoom` 0.25–2) and edits are locked while a flow runs (`ACP.canEdit()`). A normal agent needs NO code for either — the six locations above are unaffected. But if your agent ever adds its own pointer handling on the canvas, divide every `clientX/clientY - canvasContent.getBoundingClientRect()` delta by `ACP.zoom`, and return early when `ACP.canEdit()` is false. The editor toolbar's **Configure**, **Duplicate** (settings and inner connections included) and **Undo** work on your agent generically.

### 5c. `acp-canvas-undo.js` — undo/redo

Search for an existing pattern (e.g. `updateNetSpeedCalculatorConnection`); mirror it in both undo and redo. Match the lowercased display name exactly. Redo section uses `'remove'`, undo section uses `'add'`.

### 5d. `acp-file-io.js` — `.flw` load

In `restoreAgentConnection`'s two switch statements (source side + target side), add cases with the exact lowercased display name and `'add'` action:

```javascript
// SOURCE-SIDE switch:
case 'netspeed-calculator': await updateNetSpeedCalculatorConnection(sourceId, targetId, 'add', 'target'); break;
// TARGET-SIDE switch:
case 'netspeed-calculator': await updateNetSpeedCalculatorConnection(targetId, sourceId, 'add', 'source'); break;
```

### 5e. `/* global */` declarations

Top of `acp-canvas-core.js`, `acp-canvas-undo.js`, `acp-file-io.js` — add `update<AgentName>Connection` to each, so the linter knows.

---

## Step 6 · Documentation: `agentic_skill.md`

Edit `agent/agents/flowcreator/agentic_skill.md` — register the new agent so FlowCreator AI can use it:

```markdown
### <N>. <AgentName>
- **Purpose**: <One-line description>.
- **Pool name pattern**: `<agent_name>_<n>`
- **Starts other agents**: YES/NO
- **Config parameters**:
  - `<param1>`: <default> (<description>)
  - `source_agents`: [] (upstream agents — canvas connection tracking)
  - `target_agents`: [] (downstream agents to start after execution)
```

Also touch: **Connection Rules**, **Agent Categories** (Active/Terminal-Monitoring), and **Output Format Rules** if special handling is needed.

---

## Step 6b · Documentation: FlowHypervisor `monitoring-prompt.pmt` (do NOT skip)

Edit `agent/agents/flowhypervisor/monitoring-prompt.pmt`. The FlowHypervisor is the LLM watchdog that reads a running flow's logs and emits `OK` or `ATTENTION NEEDED { … }`. **An agent it does not know about is an agent it will eventually flag as stuck** — a false alarm that teaches the user to ignore the watchdog, which is worse than having no watchdog.

Three places, all required:

1. **The TYPICAL TIMING list** — one line giving the agent's expected runtime and what "too long" actually means for it. Say where the number COMES FROM (a config key, the size of the input, an external download), never a bare guess.
2. **A `<CAPS> SPECIAL NOTES:` block** (ALL-CAPS header — protocol convention) if the agent has any nuance: a long first run that downloads a toolchain, an intentionally silent period, a structured-output-on-failure that must not be read as an error, an external window, a transport/REPL timing rule.
3. **The "THINGS THAT ARE NORMAL (DO NOT FLAG)" list** — every documented degradation and every routable `status:` your agent can emit.

**⚠️ THE TRAP: an agent whose RUNTIME IS NOT KNOWABLE IN ADVANCE.** If your agent can be legitimately silent for a length nobody can predict from the config alone, the watchdog CANNOT infer that and will flag it. Say so explicitly, with the bound. Worked example — Whisperer's sound gate (2026-09-11): the recording used to be exactly `record_seconds`, and became "however long the speaker keeps talking, up to `max_record_seconds`". A healthy gated Whisperer is now silent for **up to five minutes** waiting for a human being to speak, so `WHISPERER SPECIAL NOTES` states the bound, names the log line that reveals which mode is running, and lists every `stop_reason` as normal. **If you ever change an agent from a fixed duration to a condition-driven one, this file is not optional.**

---

## Step 7 · Documentation: `README.md`

7a. **Agent count** — increment in 3 places: Overview (~L65), Key Features > Visual Workflow Designer (~L157), Workflow Agents header (~L963).
7b. **Project Structure tree** — add `│   │   │   ├── <agent_name>/          # <brief description>`.
7c. **Agent Architecture** — add the agent to either **Deterministic** or **LLM-powered** list.
7d. **Workflow Agents table** — add a row to the appropriate category (Control/Monitoring/Notification/Action/Logic-Gates/Routing/Utility). **Do this FIRST in `agents_descriptions.md` (repo root), which is the authoritative source of the canvas tooltip (see Pitfall 18)**, then mirror the row in `README.md`:
   ```markdown
   | **<agent_name>** | <Description / Purpose> | `<key>`: value<br>`target_agents`: ... |
   ```
   **The `Purpose` cell supplies both the Description menu and the sidebar tooltip.** Preserve the exact display name. Lookup prefers exact case-insensitive matches before a punctuation-normalized fallback, keeping `KyberKeyGen` distinct from `LegacyBufferKeys`.
7e. **Glossary** — `| **<AgentName>** | <One-line definition> |`.
7f. **Changelog (Recent Updates)** — prepend `- **Added <AgentName> Agent** - <brief>`.
7g. **Connection Endpoints API table** — `| /update_<agent_name>_connection/<agent_name>/ | POST | Update <agent_name> connections |`.

---

## Step 7.5 · OPTIONAL: Wrapped Chat-Agent Tool (LLM-callable)

Skip if the agent is canvas-only. Do this if Multi-Turn LLM should launch the agent as a sub-process tool ("Hey Tlamatini, SSH into 10.0.0.1 ...").

Append to `WRAPPED_CHAT_AGENT_SPECS` in `agent/chat_agent_registry.py`:

```python
ChatWrappedAgentSpec(
    key="myagent",
    template_dir="myagent",                        # MUST match agent/agents/<dir>
    tool_name="chat_agent_myagent",                # MUST start with "chat_agent_"
    tool_description="Chat-Agent-MyAgent",
    display_name="MyAgent",                        # MUST match DB agentDescription
    purpose="Do the thing. Use when the user asks about X.",
    example_request="Run MyAgent with param1='value', param2='value2'",
    aliases=("myagent", "my agent"),
    security_hints=("myagent", "keyword"),
    # poll_window_seconds=3,                       # optional, default 8
    # long_running=True,                           # for watch-loop agents
    # runs_until_stopped=True,                     # it watches and never finishes by itself (Monitor-Log)
    # quiet_while_waiting=True,                    # doing nothing is its job (Sleeper, Asker)
    # runs_a_script=True,                          # it runs the user's script: one printed line is a sign of life
),
```

`WRAPPED_CHAT_AGENT_BY_TOOL_NAME` supplies the common launcher. In `tools.py` register the template in exactly one of `_PRE_LAUNCH_PREVIEW_BY_TEMPLATE` and `_PRE_LAUNCH_PREVIEW_OBSERVATIONAL_TEMPLATES`. Review `_PROMOTE_SECTION_FIELDS_BY_TEMPLATE_DIR` for structured results and the selective Ask Execs policy in `mcp_agent.py`. See [wrapped tools](../../.mcps/create_new_mcp.md#wrapped-chat-agent-tool-workflow).

**Seed the wrapper `Tool` row (so it is toggleable in Configure Mcps/Tools).** Add a tiny migration mirroring `migrations/0121_add_chat_agent_talker_tool.py` that creates a `Tool` row with `toolDescription="Chat-Agent-MyAgent"` (the same `tool_description` as the spec). Without it the wrapper still defaults ON (fail-open) but the user has no checkbox to disable it. ⚠️ **Except in Compact mode (2026-10-02):** while the chat toolbar's Compact mode box is ON, a gate with no row reads OFF, so a wrapper without this Tool row is INVISIBLE to the model — see Common Pitfall 17.

**Dual enable-gate (do NOT bypass).** `get_mcp_tools()` binds your `chat_agent_<name>` for the LLM ONLY when BOTH (a) the wrapper Tool row `Chat-Agent-<Name>` is enabled (Configure Mcps/Tools) AND (b) the Agent row `<Name>` is enabled (Configure Agents). Disabling EITHER makes the agent invisible to the LLM (reported as unknown). This is exactly why `display_name` MUST equal the DB `agentDescription` — the Agent-row gate is keyed on `agent_<display>_status`. Verify: uncheck the agent in **Config ▸ Configure Agents** (or the wrapper in **Config ▸ Configure MCPs** — both moved into Config on 2026-09-25), ask the LLM to use it, and confirm it reports the agent as unavailable. Since 2026-10-02 the two rows are CHAINED (`compact_mode._link_rows`): ticking or unticking one in a Configure dialog does the same to the other and applies at once, with no restart — see Common Pitfall 17.

---

## Step 7.6 · MANDATORY for EVERY Multi-Turn agent: Exec Report capture

> ⚠️ **MANDATORY DIRECTIVE — NON-NEGOTIABLE (Ángela López Mendoza, 2026-06-07):** EVERY agent that can run in Multi-Turn (anything with a wrapped `chat_agent_<name>` tool from Step 7.5) **MUST be captured and shown in the Exec Report** — **observational/output agents** (Talker, Shoter, Camcorder, Recorder, AudioPlayer, VideoPlayer) and **read-only LLM agents** (Crawler, Prompter, Summarizer, File/Image interpreters, Monitor-*, Recmailer, …) **INCLUDED**, plus every newly-created agent. A Multi-Turn agent that produces **no** Exec-report row when Exec report is ON is a **defect** (this was the Talker bug: a run showed zero tables). The "state-changing only" rule is **gone**.

**Good news — capture is AUTOMATIC.** `agent/mcp_agent.py::_resolve_exec_report_spec` captures ANY wrapped `chat_agent_*` (except the management/polling helpers in `_MANAGEMENT_TOOLS`) by deriving `agent_key`/display from the wrapped chat-agent registry. **So if you did Step 7.5, your agent is already captured — you write NO Exec-report code.** The mandatory work is just to VERIFY it.

**0. (MANDATORY) Verify capture.** Run the agent in Multi-Turn with **Exec report ON** and confirm a "List of <Display> Operations" table appears. The audit test `agent.tests.ExecReportCaptureTests.test_every_multiturn_agent_is_capturable_including_observational` fails if ANY wrapped chat-agent resolves to no row — run `python manage.py test agent.tests.ExecReportCaptureTests` and keep it green.

**OPTIONAL refinement** — only for a native caption gradient or to merge a direct @tool with its wrapped launch (otherwise the readable default `.exec-report-caption` background is used and the display comes from the registry `display_name`):

**1. `agent/mcp_agent.py`** — one line in `_EXEC_REPORT_TOOLS` (to share an `agent_key` between a direct @tool and its wrapped launch, or to fix display casing):
```python
"chat_agent_myagent": ("myagent", "MyAgent"),
```
`agent_key` (lowercase, no spaces) SHOULD match the canvas-item CSS class root.

**2. `agent/static/agent/css/agent_page.css`** — two rules mirroring the canvas gradient (purely cosmetic; skip and the default caption applies):
```css
.exec-report-caption-<agent_key> {
    background: linear-gradient(135deg, #<c1> 0%, #<c2> 100%);
    color: #ffffff;  /* or #1b1b1b on light backgrounds */
}
.exec-report-<agent_key> .exec-report-cmd { border-left: 3px solid #<primary>; }
```

**3.** Dark caption → add `agent_key` to the dark-header `thead th` selector list (sets `color: #f5f5f5; background: rgba(0,0,0,0.55)`).

Verification: `python manage.py test agent.tests.ExecReportCaptureTests` is generic (incl. the all-agents audit); no per-agent test needed.

**⚠️ The row's SUCCESS/FAILED colour comes from your agent's semantic `status:`, not from its exit code.** `agent/agent_verdict.py` gives the `INI_SECTION` self-report precedence, so emit one token from its five-set closed vocabulary, make a completed read-only diagnostic exit 0 even when it finds problems, and keep degraded outputs distinct from intact completion. If a row is wrong, fix the emitted token or its membership in the ONE shared vocabulary — never add a special case to `mcp_agent.py`, re-inline a set, or write `status: <numeric return code>`. Contract: `docs/claude/exec-report.md`. Since v2.3.2 the row follows the run to the end, and a logged ERROR or `NOTHING DONE: ` line turns a row without a `status:` red.

> **⚠️ Ask Execs is NOT automatic — it is an ALLOWLIST (corrected 2026-07-14).** Your new wrapped tool will **NOT** be gated by the "Ask Execs" toggle unless you **add its tool name to `_ASK_EXECS_REQUIRED_TOOLS` in `mcp_agent.py`**. (This guide used to claim gating was automatic. It was wrong, and the gap was real: Deleter could wipe a glob of files and Whatsapper could message a real human with no prompt.) **ADD YOUR TOOL if it: DESTROYS/OVERWRITES data (tier A), REACHES A REMOTE SYSTEM / the network (tier D), or RUNS A COMMAND/SCRIPT.** **Do NOT add a MESSAGING agent (tier B — Emailer/Whatsapper/Telegrammer/Instant-Messaging-Doctor):** that tier was gated on 2026-07-14 and **REVERSED on 2026-07-26** — *"Messages must be able to be sent without asking, it depends only on AI desisicion."* Sending is the LLM's own judgement call. *(Worked example — PDFer, 2026-07-26: it only WRITES a new file, yet it joined tier A because `output_dir` + `filename` are free-form, so it can clobber an existing file exactly like File-Creator. Contrast the media agents (Shoter/Camcorder/Recorder), which stay UNGATED because they only ever write collision-proof names into ONE fixed known-folder. The question is not "does it write?" but "can it overwrite something the user cares about?")* *(Second worked example — LaTeXer, 2026-08-05: it lands in tier A on BOTH counts at once, because it writes and EDITS `.tex` sources plus a PDF at free-form paths AND it RUNS A REAL COMPILER over source that can itself execute shell commands — which is exactly why `shell_escape` defaults to OFF. When an agent qualifies under more than one heading, it still just goes in `_ASK_EXECS_REQUIRED_TOOLS` once.)* **Do NOT add it** if it is a desktop-UI or hardware agent (tier C — Keyboarder/Mouser/Windower/Playwrighter/STM32er/ESP32er/Arduiner/ESPHomer/Blenderer/Unrealer: Angela keeps these ungated for SPEED, because the operation is *visible while it happens*), or if it is read-only / observational / a management-polling helper. Pinned in both directions by `agent/test_ask_execs_allowlist.py` — that test will FAIL if you get it wrong. The permission dialog's "shell" line comes from `_infer_execution_shell(tool_name, args)` — add a branch there if your tool runs through an unusual shell/interpreter (else it falls back to the platform shell). See `docs/claude/multi-turn.md` → *Ask Execs*.

---

## Step 7.7 · REQUIRED if Step 7.5 done: Flow-Generator Mapping

`agent_page_chat.js` → `_mapToolArgsToAgentConfig(canonicalName, rawArgs, _toolName)` — add a branch:

```javascript
// ── MyAgent ──
} else if (lower === 'myagent') {
    set('param1', pairs.param1);
    set('param2', pairs.param2 || pairs.alt_name);
    const nested = collectDotted('nested');
    if (Object.keys(nested).length > 0) config.nested = nested;
```

Rules:
- Use `set(key, value)` — it refuses empty strings, protecting template defaults from the deep-merge.
- Field names MUST match `config.yaml` keys EXACTLY (mismatch = silent default-fallback).
- Dotted nested keys (`smtp.host=...`) → `collectDotted('smtp')`.
- Never set `config.target_agents` / `config.source_agents` here — `_generateAndDownloadFlow` does that with cardinal-suffixed pool names.

Test by dragging the agent into the ACP once and noting the dialog field names verbatim. Any new dialog must reuse `dialog_theme.css` and `dialog_policy.js`; any JavaScript/CSS/template change must bump `STATIC_VERSION`.

---

## Step 7.8 · MANDATORY for Multi-Turn agents: a Catalog-of-Prompts example

> ⚠️ **MANDATORY DIRECTIVE — NON-NEGOTIABLE (Ángela López Mendoza, 2026-06-07).** If you did Step 7.5 (the agent is **Multi-Turn-capable** via a wrapped `chat_agent_<name>` tool), you **MUST** seed **at least ONE** example prompt for it into the **Catalog of Prompts**. This is a hard completion gate: a Multi-Turn agent shipped **without** a catalog prompt is **INCOMPLETE** and the task is **not done**. (A canvas-only agent with NO wrapped tool is exempt.) Do NOT skip this.

Add a migration `agent/migrations/<NNNN>_add_<agent_name>_demo_prompts.py` that seeds rows into the **`Prompt`** model (`idPrompt`, `promptName='prompt-<N>'`, `promptContent`):

```python
from django.db import migrations

# At least ONE demo prompt for a Multi-Turn agent (1 minimum; tiered basic/medium/hard is the gold standard).
DEMO = (
    "**<Task title>**\n"
    "Use chat_agent_<agent_name> for <one safe action>. "
    "Stop if <condition>. Report <result>. End with END-RESPONSE."
)
_NEW_PROMPTS = ((<next_free_slot>, DEMO, '<category>', <sort_rank>),)

def add_demo_prompts(apps, schema_editor):
    Prompt = apps.get_model('agent', 'Prompt')
    for pid, content, category, rank in _NEW_PROMPTS:
        Prompt.objects.update_or_create(
            idPrompt=pid,
            defaults={'promptName': f'prompt-{pid}', 'promptContent': content,
                      'category': category, 'sort_rank': rank},
        )

def remove_demo_prompts(apps, schema_editor):
    Prompt = apps.get_model('agent', 'Prompt')
    for pid, content, category, rank in _NEW_PROMPTS:
        Prompt.objects.filter(idPrompt=pid, promptName=f'prompt-{pid}', promptContent=content,
                              category=category, sort_rank=rank).delete()

class Migration(migrations.Migration):
    dependencies = [('agent', '<previous_migration_name>')]
    operations = [migrations.RunPython(add_demo_prompts, remove_demo_prompts)]
```

Rules (do not break the catalog):
- Seed new `Prompt` rows in `agent/migrations/<NNNN>_add_<name>_demo_prompts.py` at `max(idPrompt) + 1` with `promptName='prompt-<N>'`, `promptContent`, `category` and `sort_rank`. Leave gaps intact. `GET /agent/list_prompts/` groups visible rows by `views.PROMPT_CATEGORY_ORDER`, then `sort_rank` and `idPrompt`. Use increments of 10, prerequisites first. Reserve 10 for the Step-by-Step opener and keep 0 last. Register new labels in `views.PROMPT_CATEGORY_ORDER` and each guided opener in `agent/test_prompt_catalog_contiguous.py` (`expected_first`). The opener must name the checkbox and wait for the user. The legacy fallback tolerates gaps, with `MAX_PROMPTS=256`. Keep 90–93 retired, 121–122 hidden, Getting Started first and `voice_commands` absent. See `agent/test_voice_commands_catalog.py`.
- Place simpler tasks first. Insert a rank between two neighbors when needed, such as 45 between 40 and 50. Keep prerequisite tasks before their dependents. Run `test_known_section_openers` and `test_every_section_opens_with_a_genuine_step_by_step_wizard`. The category list is data-driven. Leave past migrations intact.
- `tools_dialog.js::classifyPromptModes` reads the text. `chat_agent_*` or Multi-Turn sets Multi-Turn and Exec Report. A supported ACPX tool or skill also enables ACPX. Keep prohibited tools inside a separate “do not use …” clause for the ACPX scan. Mention the Step-by-Step checkbox explicitly for guided pacing. Test the resulting badges and switches.
- The prompt must drive the new agent via `chat_agent_<agent_name>`, with a **realistic, SAFE** task (the daily chat test may run it — no destructive ops).
- **Card text**. Give each prompt a short task title. Keep simple requests direct. Put user fields `[[ … ]]` first when needed and state what to do if they are empty. Name any optional default and stop for missing required data. Reserve `{{ … }}` for runtime values and `< … >` for report slots. Preserve exact tool calls, permissions, limits, stop conditions and expected output. Use safe, repeatable `chat_agent_<name>` tasks and follow the Temp/Templates policy for scratch paths.
- Run `python/python.exe -u scripts/prompt_catalog_visible.py` from the repository root. Keep Chrome in the foreground while Playwright checks the inserted text and modes. Test execution separately.
- Implement the reverse migration (delete the seeded rows) and set `dependencies` on the previous migration. Then `python manage.py migrate` and confirm the prompt shows in the `#prompts-catalog` modal.

---

## Step 8 · Lint

```bash
python -m ruff check           # fix ALL issues
npm run lint                   # fix errors only (ignore warnings)
```

---

## Step 9 · Self-Update & Self-Modify Carriage (ship the agent to users + Tlamatini's own source)

Verify both paths for each edition. Existing installations receive the executable templates
through **self-update**. **Self-modify** needs a complete source snapshot and accurate
instructions. A working source checkout alone cannot prove either installation path.

- **Self-update release** — `build.py` ships the whole `agent/agents/` tree via
  `optional_dir_copies` (carrier mechanism 3) plus the PyInstaller import graph, so
  `agents/<agent_name>/` auto-ships. On update, `apply_update.ps1` does `agents -> agents_backup`
  then drops the new version in, so your agent lands.
- **Self-modify snapshot** — `copy_source_assets.py` walks the source tree and redacts `config.yaml`. Register required scripts, shared helpers, templates and tests in `REQUIRED_SNAPSHOT_FILES` when their absence would break a rebuild. Update `Tlamatini/agent/Tlamatini.md` with the exact names, arguments and failure conditions.
- **Your migration's rows reach EXISTING users** — the new `Agent` row, the
  `Chat-Agent-<Name>` `Tool` row (Step 7.5), and the demo `Prompt` rows (Step 7.8) are applied
  to the user's existing database by the self-update's **post-update migrate**: the updater
  stages the user's DB through `DB/ToLoad` and `manage.py::_run_post_update_migrate_if_flagged`
  runs `migrate` on the next launch (see `apply_update.ps1` step 3b + `manage.py`). So just ship
  the migration normally — the user keeps their chat history + toggles AND gets your new agent.

**New third-party libraries** must be
1. pinned in `requirements.txt`,
2. asserted in `build.py` — add the import name to `_AGENT_RUNTIME_IMPORTS`, the shared
   carried-tree verification list (and `_CARRIED_PYTHON_REQUIRED_IMPORTS` if needed by the
   initial interpreter probe), so the build refuses an incomplete agent runtime, and
3. assigned to the interpreter that actually executes it. Pool-only libraries, including
   their native DLLs, belong in carried `python/`; do not duplicate them in `_internal`.
   Add PyInstaller `--collect-all` / `--hidden-import` only for a proven frozen web-process
   dependency. Keep `_FROZEN_POOL_ONLY_MODULES` and its archive checks consistent with
   real call paths. See `docs/self-management-carriage.md` for the ownership contract.

**(MANDATORY) Verify carriage with the two inclusion sweeps — both must exit CLEAN:**
```bash
python .claude/skills/tlamatini-self-modify-inclusion/scripts/sweep_self_modify.py
python .claude/skills/tlamatini-self-update-inclusion/scripts/sweep_self_update.py
```
They confirm the new agent source ships, secrets are redacted, every `build.py` input survives,
the updater preserve lists stay coherent, and new migrations reach users. Full runbooks: the
**`tlamatini-self-modify-inclusion`** and **`tlamatini-self-update-inclusion`** skills.

---

## Summary Checklist

```
[ ] 1. agent/agents/<agent_name>/<agent_name>.py + config.yaml
    [ ] _IS_REANIMATED set BEFORE logging.basicConfig
    [ ] Reanimation marker in main() after write_pid_file()
    [ ] If polls source logs: reanim offset save/load
    [ ] If feeds Parametrizer: INI_SECTION_<TYPE><<<...>>>END_SECTION_<TYPE>
        with a SINGLE atomic logging.info() call per section, registered in
        _PARAMETRIZER_OUTPUT_FIELDS (agent_contracts.py), then regenerate the
        flow catalog. SECTION_AGENT_TYPES and views.PARAMETRIZER_SOURCE_OUTPUT_FIELDS
        are DERIVED; verify them without hand-editing them. Update the README table.
    [ ] TRUTHFUL semantic `status:` from exactly one of agent_verdict.py's five sets;
        it OUTRANKS the exit code and decides the Exec-Report colour. Diagnostic or
        intact completion => green; degraded/not-done/error => red. Never place a
        numeric return code in status; emit returncode + success separately, and run
        agent.test_status_vocabulary
    [ ] Nothing done => one `NOTHING DONE: <reason>` line or an ERROR line; a repaired
        attempt => WARNING. Watches forever or waits on purpose => runs_until_stopped /
        quiet_while_waiting in its ChatWrappedAgentSpec (Step 7.5)
    [ ] Runs a program => the shared time limit block and one of the three general entries;
        runs the user's own script => also runs_a_script=True (Pitfall 21)
[ ] 2. update_<agent_name>_connection_view in views.py + URL in urls.py
[ ] 3. Migration → `python manage.py migrate`
    [ ] Decide single-word vs multi-word display name (drives all name forms)
    [ ] ⛔ MANDATORY: add `"<agent_dir>": "<Exact Display Name>"` to the `overrides`
        map in `agent/services/agent_paths.py::display_name_from_agent_type` — the
        boot repopulate WIPES the Agent table and re-derives the name from there,
        so the migration alone ships a `str.title()`-mangled label ("Pdfer")
    [ ] Use the HYPHENATED form if `acp-canvas-core.js` only tests a hyphenated
        literal for this agent, else the connection is silently never saved
    [ ] Keep `chat_agent_registry.display_name` byte-identical (enable gate)
    [ ] `python manage.py test agent.test_agent_display_names` stays green
[ ] 4. agentic_control_panel.css: UNIQUE 4-color gradient + .canvas-item.<class>-agent
       normal + hover (no per-agent gradient in JS — sidebar inherits)
[ ] 5. JS (CORRECT NAME FORM PER CONTEXT):
    [ ] 5a connector in acp-agent-connectors.js
    [ ] 5b acp-canvas-core.js × 6: classMap HYPHENATED, AGENTS_NEVER_START_OTHERS
        HYPHENATED, populateAgentsList = shared helper (no per-agent gradient),
        removeConnection/removeConnectionsFor/mouseup all match the lowercased display name
    [ ] 5c acp-canvas-undo.js undo+redo match the lowercased display name
    [ ] 5d acp-file-io.js BOTH switches match the lowercased display name
    [ ] 5e /* global */ updated in all 3 files
[ ] 6. agentic_skill.md entry
[ ] 6b. flowhypervisor/monitoring-prompt.pmt: TYPICAL TIMING line + <CAPS> SPECIAL
       NOTES + the DO-NOT-FLAG list. MANDATORY when the agent's runtime is not
       knowable from its config alone (a condition-driven stop, a long first-run
       download, an intentionally silent stretch) — the watchdog cannot infer it
       and WILL raise a false alarm.
[ ] 7. README.md: count, structure, classification, Workflow table (Purpose = ACP
       Description menu + sidebar tooltip text), Glossary, Changelog, API endpoint
[ ] 7.5 For Multi-Turn, add ChatWrappedAgentSpec and the matching Chat-Agent-<Display>
       Tool row. Check both Agent and Tool gates, including missing rows in Compact mode.
       Register exactly one pre-launch preview class and validate typed arguments.
[ ] 7.6 (MANDATORY for EVERY Multi-Turn agent) Exec-report capture is AUTOMATIC
       (no code if Step 7.5 done — observational agents INCLUDED) — VERIFY a
       "List of <Agent> Operations" table appears with Exec report ON, and keep
       ExecReportCaptureTests (incl. the all-agents audit) green. Optional:
       _EXEC_REPORT_TOOLS entry + CSS caption gradient for native styling.
[ ] 7.7 (REQUIRED if 7.5) Flow-Generator branch in _mapToolArgsToAgentConfig
       (set() helper, no empty strings, no target/source_agents)
[ ] 7.8 (MANDATORY if 7.5 — Multi-Turn agent) ≥1 Catalog-of-Prompts example seeded
       via a Prompt-model migration (append-only idPrompt/prompt-N, SAFE task driving
       chat_agent_<name>) → migrate → appears in #prompts-catalog. A Multi-Turn agent
       WITHOUT a catalog prompt is INCOMPLETE.
[ ] 8. ruff check (fix all) + npm run lint (fix errors); manual sidebar/canvas color parity
[ ] 9. Verify self-update migration of Agent, Tool and Prompt rows and self-modify
       carriage of templates, helpers, tests and Tlamatini.md. Include each new
       dependency in requirements.txt + build.py
       (_AGENT_RUNTIME_IMPORTS plus interpreter ownership; frozen collection only when
       the web process actually uses it). VERIFY both inclusion sweeps exit CLEAN:
       sweep_self_modify.py + sweep_self_update.py
```

## Extending an existing agent: LaTeXer's style contract (2026-09-15)

LaTeXer's 30-style collection is an extension of an existing agent, not 30 new agents or eight replacement templates. Its `list_styles` action discovers IDs without TeX; compilation still needs an installed engine. When extending an agent this way, update config inputs, the wrapped description, canvas argument mapping, structured output contract, promoted result fields and FlowCreator's reference together. Keep scalar types such as `style_cover: false` intact.

LaTeXer's `latexer_styles.py`, `latexer_artwork.py` and `latexer_design.py` are flat siblings copied with the template. Test from a copied pool without an importable Django package, not only from the source tree. Preserve legacy defaults and existing complete source documents. The [LaTeXer style guide](../../agent/agents/latexer/STYLES.md) provides the catalogue, integration fields and reproducible checks.

## Central model settings contract (2026-09-20)

Any new configurable AI model, recognition engine or voice must be represented in
`agent/agents/model_settings.py::FIELDS`; the current registry exposes 38 fields
across six categories for 21 model-backed agents. Record its global key, group,
default, agent YAML path, kind, choices, fallback and optional/empty semantics.
Use quoted `"@config"` in templates and resolve registered values in `load_config`
through the stdlib-only portable helper, preserving literal overrides. Do not
import Django or `agent.*` from an isolated agent. Core services must consume their
registered global key; a selector without a consumer is incomplete.

Carry the registry both as compiled `agent.agents.model_settings` for frozen web
services and loose `agents/model_settings.py` for portable agents. Prepare and
refresh isolated/reused copies through `get_agents_root()`; never derive data
paths from compiled service `__file__`. `CONFIG_PATH` selects the global config;
read YAML/JSON as UTF-8, accepting a BOM. Non-model agents must not depend on this
helper. Preserve credentials and existing explicit user configuration.

Wrapped chat forces global model defaults before explicit tool arguments; the
standalone MCP resolves inherited template values before overrides. Parametrizer
and planners preserve `"@config"` and explicit strings. Update the canonical
`docs/model_configuration.md` field table, public docs, prompt/FlowCreator/
FlowHypervisor guidance and generated catalogs. Test next-load inheritance,
explicit overrides, optional blanks and visible dialog save/reopen. Run
`check_agent_runtimes` in source and fresh frozen modes, including without a
self-modification snapshot; the frozen build must pass it before packaging.
Run both self-update and self-modify inclusion sweeps as complementary checks.

## Image/video error reporting and recovery (2026-09-26)

Image/video model failures accumulate in one shared, themed, non-modal fatal-error dialog with an audible notification. Tlamatini keeps running: preserve its retry/tactic ladder, cancellation controls and configured flow recovery routes. Keep the configured model identities; never report a surviving observer or raw concatenation as successful analysis. Dismiss hides the dialog while retaining its history; new failures reopen it. See [the shared behavior and verification contract](../../../docs/visual-analysis-errors.md).

## Direct chat dictation and developer visibility (2026-09-27)

The microphone beside Send is an internal input service, not a newly registered
workflow agent or an External MCP. It reuses Whisperer through an authenticated
same-origin WebSocket, then submits text through the existing chat form. It adds
no agent/tool catalog entry. The child runs under source/carried Python without
a separate console; diagnostics use the main app logger. Angela's visible-work
rule governs developer commands and verification, not extra windows in the
end-user product. Keep that distinction when applying this runbook.
