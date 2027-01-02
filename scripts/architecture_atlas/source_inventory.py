# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Explicit local source additions shared by the architecture map and its verifier."""

PQC_AGENTS = ('kyberkeygen', 'kyberencryptor', 'kyberdecryptor', 'kybersigner',
              'kyberverifsign', 'kybercertissuer')

DOCUMENT_SOURCE_ADDITIONS = {
    "Tlamatini/agent/migrations/0230_catalog_guard_corrections.py",
    "Tlamatini/agent/prompt_catalog_v2.py",
    "Tlamatini/agent/catalog_dispatch_check.py",
    "Tlamatini/agent/test_catalog_native_routes.py",
    "Tlamatini/agent/test_catalog_local_components.py",
    "scripts/prompt_catalog_routes.py",
    "docs/changes/2027-01-02-v2.5.3.md",
    "docs/changes/2027-01-01-v2.5.2.md",
    "docs/changes/2026-12-31-v2.5.1.md",
    "docs/changes/2026-12-29-v2.5.0.md",
    "docs/changes/2026-12-27-v2.4.1.md",
    "docs/changes/2026-12-27-v2.4.0.md",
    "docs/changes/2026-12-27-v2.3.2.md",
    "docs/changes/2026-12-27-v2.3.1.md",
    "docs/changes/2026-12-22-v2.3.0.md",
    "docs/changes/2026-12-19-v2.2.2.md",
    "docs/changes/2026-12-17-v2.2.1.md",
    "docs/changes/2026-12-14-v2.2.0.md",
    "docs/firmware-development.md",
    "Tlamatini/agent/agents/firmware_boards.json",
    "Tlamatini/agent/agents/tlamatini_hardware.py",
    "Tlamatini/agent/test_firmware_profiles.py",
    "scripts/check_firmware_projects.py",
    "docs/changes/2026-12-13-v2.1.1.md",
    "docs/changes/2026-12-12-v2.0.0.md",
    "Tlamatini/agent/migrations/0229_compact_prompt_catalog.py",
    "Tlamatini/agent/prompt_catalog_v1.py",
    "Tlamatini/agent/test_compact_prompt_catalog.py",
    "Tlamatini/agent/test_catalog_admission.py",
    "Tlamatini/tests_e2e/test_prompts_catalog_visual.py",
    "docs/prompt-catalog.md",
    "scripts/prompt_catalog_visible.py",
    'Tlamatini/agent/canvas_documents_context.py',
    'Tlamatini/agent/static/agent/css/canvas_tabs.css',
    'Tlamatini/agent/static/agent/js/agent_page_canvas_tabs.js',
    'scripts/canvas_workspace_visible.py',
    'scripts/check_canvas_quality.py',
    'scripts/architecture_atlas/source_inventory.py',
    'scripts/check_pqc_documentation.py',
    'docs/post-quantum-agents.md',
    'docs/verification/2026-12-11-post-quantum-agents.md',
    'Tests/test_pqc_frontend.cjs',
    'scripts/pqc_agents_visible.py',
    'scripts/pqc_chat_visible.py',
    'scripts/run_pqc_regressions.py',
    'scripts/sync_pqc_backend.py',
    'Tlamatini/agent/agents/legacybufferkeys/config.yaml',
    'Tlamatini/agent/agents/legacybufferkeys/legacybufferkeys.py',
    'Tlamatini/agent/migrations/0228_legacy_buffer_keys.py',
    'Tlamatini/agent/migrations/0230_legacy_buffer_keys.py',
    'Tlamatini/agent/test_legacy_buffer_keys_migration.py',
    'Tlamatini/agent/migrations/0227_post_quantum_agents.py',
    'Tlamatini/agent/migrations/0229_post_quantum_agents.py',
    'Tlamatini/agent/test_pqc_crypto.py',
    'Tlamatini/agent/test_pqc_integration.py',
    'Tlamatini/agent/test_pqc_lifecycle.py',
    'Tlamatini/agent/test_pqc_surface_documentation.py',
} | {
    f'Tlamatini/agent/agents/{agent}/{filename}'
    for agent in PQC_AGENTS for filename in ('config.yaml', f'{agent}.py', 'pqc_backend.py')
}


def application_paths(tracked, additions):
    """Respect a local source move without staging it or hiding other missing files."""
    files = tracked | DOCUMENT_SOURCE_ADDITIONS.intersection(additions)
    for extension in ('config.yaml', 'legacybufferkeys.py'):
        new = f'Tlamatini/agent/agents/legacybufferkeys/{extension}'
        if new in files:
            files.discard(new.replace('legacybufferkeys', 'kyber_keygen'))
    return sorted(files, key=str.lower)
