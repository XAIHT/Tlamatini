---
name: create-new-agent
description: Consult the nine-step guide before adding or renaming a workflow agent. Covers templates, naming, Agent and Tool rows, canvas wiring, Parametrizer, flow generation, self-modify and self-update.
metadata:
  openclaw:
    emoji: "📘"
  tlamatini:
    runtime: in-process
    requires_tools: []
    requires_mcps: []
    budget:
      max_iterations: 2
      max_seconds: 30
      max_tokens: 60000
    permissions:
      filesystem:
        read:
          - "Tlamatini/.agents/workflows/create_new_agent.md"
        write: []
      shell:   []
      network: deny
      db:      deny
    inputs: []
    outputs:
      - { name: guide_path, type: string, required: true,
          description: "Absolute path of the canonical guide that was consulted." }
    triggers:
      keywords:
        - "new agent"
        - "add agent"
        - "create agent"
        - "scaffold agent"
        - "create new agent"
        - "add a workflow agent"
        - "register a new ACP agent"
        - "agent contract"
        - "agent migration"
        - "agentDescription"
        - "crear agente"
        - "nuevo agente"
      file_globs:
        - "Tlamatini/agent/agents/**/*"
        - "Tlamatini/agent/migrations/[0-9]*.py"
        - "Tlamatini/agent/static/agent/js/acp-*.js"
        - "Tlamatini/agent/static/agent/css/agentic_control_panel.css"
---
<!--
═══════════════════════════════════════════════════════════════════
  ✦  T L A M A T I N I  ✦   —   "one who knows"
  Created by  Angela López Mendoza   ·   @angelahack1
  Developer · Architect · Creator of Tlamatini
  Tlamatini Author Banner — do not remove (Angela's name is kept in every build)
═══════════════════════════════════════════════════════════════════
-->

# Create New Agent — canonical reference

> Latest released version: **[v2.5.1](../../../../docs/changes/2026-12-31-v2.5.1.md)**.


> **HEADLESS IS FORBIDDEN. VISIBLE FOREGROUND EXECUTION ONLY.** Every command, automated test, diagnostic, script, build, agent and browser must run in a visible foreground window on Angela's real desktop. Use forked CMD/PowerShell windows, `execute_forked_window: true`, and `headless: false`. Monitor live; if visibility cannot be confirmed, do not run. Read the [mandatory execution policy](../../../../TestsVisiblesAndVisibleExecutionFromClaude2Codex.md).

Use `create-new-agent` to read the contract and `tlamatini-new-acp-agent` to plan implementation. Start with [the canonical workflow](../../../.agents/workflows/create_new_agent.md). Paths below starting with `agent/` are relative to `Tlamatini/`.

## Nine steps for a workflow agent

1. Register the exact display name in `agent/services/agent_paths.py::display_name_from_agent_type` before seeding the database. In `agent/agents/<name>/`, create `<name>.py` and `config.yaml`. Follow Shoter’s startup guard. Set `FOR_DISABLE_CONSOLE_CTRL_HANDLER=1` before third-party imports and read `_IS_REANIMATED` before configuring logging. Append on resume, write the PID on start and remove it in `finally`. Wait for downstream agents to stop before starting them.
2. Add the authenticated connection view and route in `agent/views.py` and `agent/urls.py`. Validate the session and pool path, handle add/remove in both directions and preserve unrelated YAML.
3. Seed the `Agent` row with the exact display name. Check each edition’s migration graph. Preserve preferences and existing IDs.
4. Add a unique four-color gradient with normal and hover rules in `agentic_control_panel.css`. Let the sidebar inherit it through `applyAgentToolIconStyle`.
5. Check wiring in `acp-agent-connectors.js`, `acp-canvas-core.js`, `acp-canvas-undo.js` and `acp-file-io.js`. Preserve punctuation. Test the actual dialog, edits, undo/redo and a saved/reopened `.flw`.
6. Add config fields, capabilities and selection rules in FlowCreator’s `agentic_skill.md`, plus timing, log markers, errors and expected silence in FlowHypervisor’s `monitoring-prompt.pmt`. Keep slots, lifecycle flags, secret paths and structured fields in `agent/services/agent_contracts.py`. Emit a complete atomic `INI_SECTION_<TYPE>` on success and refusal. Parametrizer derives producers from the generated catalog.
7. Update the exact tooltip row in `agents_descriptions.md`, the README, Book, `agent/Tlamatini.md` and relevant manuals. For Multi-Turn follow `create-new-mcp`. Register a `ChatWrappedAgentSpec`, seed its `Chat-Agent-<Display>` Tool row and safe Prompt, check both enable gates, preview and Exec Report, and map typed arguments in `_mapToolArgsToAgentConfig`. Use a short task title, preserve tool names and guards, and rank the card without changing existing IDs. Run `python/python.exe -u scripts/prompt_catalog_visible.py` and keep Chrome in the foreground.
8. Run the regression suites, Ruff, ESLint and the visible browser checks. Check migration drift and regenerate the catalog as described below.
9. Verify self-modify and self-update independently. Check `copy_source_assets.py`, runtime files, migration delivery and `build.py` interpreter ownership. Run `sweep_self_modify.py` and `sweep_self_update.py`. Report source evidence separately from installed checks.

## Post-quantum example

Use `KyberKeyGen` (`kyberkeygen`), keeping legacy `LegacyBufferKeys` (`legacybufferkeys`) distinct. `KyberEncryptor` and `KyberDecryptor` use ML-KEM-1024 for key establishment. `KyberSigner`, `KyberVerifSign` and `KyberCertIssuer` use ML-DSA-87 for signatures. Pass protected private-key references only. See [parameters and tests](../../../../docs/post-quantum-agents.md).

## Implementation safeguards

- Use the connection fields for the declared slot shape. `source_agents` monitors inputs, `target_agents` starts downstream work and `output_agents` carries special wiring for Stopper, Ender and Cleaner. For exceptions consult the canonical guide.
- Place scratch files in `TLAMATINI_TEMP` under the application and templates under `TLAMATINI_TEMPLATES`. Preserve explicit destinations. Keep Mover/Deleter path guards and deletion scope intact.
- Reuse `dialog_theme.css` and `dialog_policy.js`. Check `ACP.canEdit()`, compensate for `ACP.zoom`, use `LONG_OPERATION_DISABLED_MENU_BUTTONS` and `restoreMenuControlsAfterOperation()`, and update `STATIC_VERSION` for frontend changes.

## Output

Return `guide_path` pointing to the resolved `Tlamatini/.agents/workflows/create_new_agent.md` after reading it. A planning result alone proves no installation or test.

## Flow, model and packaging checks

- Regenerate `agent/agents/flowcreator/flow_catalog.json` with `python scripts/update_flow_catalog.py`, then run it with `--check`. Validate slots and lifecycle against [the inventory](../../../../docs/agent-coverage.md). Keep Ender inputs explicit, its kill list separate, and Counter L/G outputs distinct. Give Parametrizer one source, one target and valid `_parametrizer_mappings`. Check desktop geometry before input. `input_sent` proves delivery only.
- For models, engines and voices follow [model configuration](../../../../docs/model_configuration.md). Pair every `model_settings.py::FIELDS` entry with a real consumer. Preserve `"@config"` inheritance, explicit overrides and optional blanks. Resolve defaults before chat arguments. Carry the helper via `get_agents_root()` and `CONFIG_PATH`. Keep portable agents independent of Django.
- For a long-lived service use [Terminater](../../../../docs/terminater.md) as the loopback, token-protected example. Include the web modules and verification command in the frozen import graph. Keep portable engines alongside the template. Report semantic status separately from exit codes. Verify `check_agent_runtimes` in source and in the authorized frozen build without relying on a self-modify tree.
- For an agent that takes steps or works another program use [Tlachihuani-Controller](../../../../docs/tlachihuani-controller.md) as the example. Test Parametrizer as its source and as its target: text from another agent must never become a step. Keep its release check away from the program installed on the computer that builds.
