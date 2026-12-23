---
name: create-new-mcp
description: Choose the right Tlamatini integration for a direct tool, wrapped workflow agent, MCP context provider, external MCP or skill. Check Tool and Agent gates, Compact mode, Exec Report and stdio discovery.
metadata:
  openclaw:
    emoji: "🧩"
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
          - "Tlamatini/.mcps/create_new_mcp.md"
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
        - "new tool"
        - "add tool"
        - "new mcp"
        - "add mcp"
        - "create new mcp"
        - "create mcp"
        - "register tool"
        - "context provider"
        - "system metrics tool"
        - "file search tool"
        - "tools.py"
        - "factory.py"
        - "mcp checkbox"
        - "crear herramienta"
        - "nuevo mcp"
        - "herramienta de chat"
        - "wrapped chat agent"
        - "chat_agent_"
      file_globs:
        - "Tlamatini/agent/tools.py"
        - "Tlamatini/agent/chat_agent_registry.py"
        - "tlamatini_mcp_server.py"
        - "Tlamatini/agent/mcp_*_server.py"
        - "Tlamatini/agent/mcp_*_client.py"
        - "Tlamatini/agent/rag/chains/*.py"
        - "Tlamatini/agent/rag/chain_*_lcel.py"
        - "Tlamatini/agent/rag/factory.py"
        - "Tlamatini/agent/migrations/[0-9]*_*tool*.py"
        - "Tlamatini/agent/migrations/[0-9]*_*mcp*.py"
        - "Tlamatini/agent/migrations/[0-9]*_post_quantum_agents.py"
---
<!--
═══════════════════════════════════════════════════════════════════
  ✦  T L A M A T I N I  ✦   —   "one who knows"
  Created by  Angela López Mendoza   ·   @angelahack1
  Developer · Architect · Creator of Tlamatini
  Tlamatini Author Banner — do not remove (Angela's name is kept in every build)
═══════════════════════════════════════════════════════════════════
-->

# Create New MCP / Tool — canonical reference

> Latest released version: **[v2.3.0](../../../../docs/changes/2026-12-22-v2.3.0.md)**.


> **HEADLESS IS FORBIDDEN. VISIBLE FOREGROUND EXECUTION ONLY.** Every command, automated test, diagnostic, script, build, agent and browser must run in a visible foreground window on Angela's real desktop. Use forked CMD/PowerShell windows, `execute_forked_window: true`, and `headless: false`. Monitor live; if visibility cannot be confirmed, do not run. Read the [mandatory execution policy](../../../../TestsVisiblesAndVisibleExecutionFromClaude2Codex.md).

Start with [the canonical guide](../../../.mcps/create_new_mcp.md). `get_mcp_tools()` returns LangChain tools for the unified agent. Choose the integration that owns the work.

## A wrapped workflow agent

Use an isolated template when the action already belongs to a workflow agent. Follow `create-new-agent` for a new template. In `agent/chat_agent_registry.py` add a `ChatWrappedAgentSpec` with the exact directory, display name, `chat_agent_<key>`, `Chat-Agent-<Display>`, purpose, example, aliases, security hints and verbatim path fields.

- Seed the matching Agent and Tool rows, preserve choices, and add a safe Prompt. Both gates must allow the wrapper. A missing row is disabled in Compact mode and enabled outside it. The registry adds the wrapper to `tools.tool_gate_table()`. Use a short task title, preserve tool names and guards, and rank the card without changing existing IDs. Run `python/python.exe -u scripts/prompt_catalog_visible.py` and keep Chrome in the foreground.
- Check the Parametrizer-style parser against the YAML. Classify each template in exactly one preview group. Review the selective Ask Execs allowlist separately. Keep read-only verification in Exec Report. Map arguments to typed flow fields with `_mapToolArgsToAgentConfig`.
- Test a real launch, the structured results, the Exec Report table and reopening the generated flow. Retain the original spelling of file paths. A wrapper alone requires no new Mcp row, context chain or ACPX CLI registration.

### The six post-quantum agents

| Canvas | Multi-Turn | MCP stdio |
|---|---|---|
| `KyberKeyGen` | `chat_agent_kyberkeygen` | `kyberkeygen` |
| `KyberEncryptor` | `chat_agent_kyberencryptor` | `kyberencryptor` |
| `KyberDecryptor` | `chat_agent_kyberdecryptor` | `kyberdecryptor` |
| `KyberSigner` | `chat_agent_kybersigner` | `kybersigner` |
| `KyberVerifSign` | `chat_agent_kyberverifsign` | `kyberverifsign` |
| `KyberCertIssuer` | `chat_agent_kybercertissuer` | `kybercertissuer` |

Root `tlamatini_mcp_server.py` discovers the template directories independently. Verify the right column with `--list` from this checkout. Preserve legacy `legacybufferkeys` separately. ML-KEM-1024 establishes a secret for encryption. ML-DSA-87 signs and verifies. Pass DPAPI references only. [Parameters and limits](../../../../docs/post-quantum-agents.md).

## Other integrations

- **Direct action in Django**. Define the synchronous `@tool` in `agent/tools.py`, register it in `tools.tool_gate_table()` and seed the matching Tool toggle. Verify the status key and dynamic checkbox in Multi-Turn and Compact mode. Assign web dependencies to frozen collection and pool dependencies to carried Python.
- **Context before the answer**. Add the server, client, sidecar, startup, `rag/factory.py` status mapping and all consuming chains. Seed an Mcp row and update the explicit UI checkboxes. The existing providers are System-Metrics and Files-Search. Check persistence and reconnect. Both flows are required when offering an action and context together.
- **External MCP**. For a third-party server consult `adding-external-mcp` and use the catalog. Keep the four transports, ten supervisors, inactive defaults, tombstones and runtime provisioning intact. Use `external_mcp_defaults.py` for defaults. Public builds clear `TLAMATINI_BUNDLE_EXTERNAL_MCPS`.
- **Procedural skill**. Use `SKILL.md` discovery. Test the plan delivered by `invoke_skill` separately from any execution.

Resolve application-owned scratch paths through `agent/path_guard.py`. Respect explicit destinations, the Mover/Deleter guards and application template roots. Use the shared dialog policy and update `STATIC_VERSION` for frontend edits.

## Output

Return the resolved `Tlamatini/.mcps/create_new_mcp.md` path in `guide_path` after reading it.

## Model configuration for tools and MCPs (2026-09-20)

The central `agent/agents/model_settings.py` registry owns the built-in model,
engine and voice fields (38 settings, 21 model-backed agents). Add a metadata
entry and a real consumer when introducing another configurable built-in model;
do not add a disconnected selector or hardcoded tag. Wrapped chat seeds globals
before explicit tool arguments. Standalone `tlamatini_mcp_server.py` resolves
missing/`"@config"` template fields before applying invocation overrides and
carries `model_settings.py` plus `CONFIG_PATH` into isolated child runtimes.
Literal YAML choices remain standalone overrides. Credentials and provider URLs
remain separate; external MCP/ACPX providers keep their own model configuration.

Use compiled imports in frozen web services and `get_agents_root()` for portable
assets. Never read loose source relative to a frozen service's `__file__`, and
never require a self-modify source tree just to execute a tool. Preserve inheritance
in Parametrizer/flow mappings. Run the source/frozen `check_agent_runtimes` gate
and targeted wrapper tests, then both inclusion sweeps. The full field map,
validation API, optional values and lifecycle rules are in `docs/model_configuration.md`.
