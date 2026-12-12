# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Exercise the catalog in a disposable test DB, stopping at a scripted model reply.

Run from the repository root in a foreground console:
    python/python.exe -u scripts/prompt_catalog_routes.py

This deliberately cannot authorize real messages, agent launches or account
creation. The component tests use temporary files and real in-process handlers.
"""
import json
import os
from pathlib import Path
import sys
import time

from prompt_catalog_visible import ROOT, SCRIPTS, SOURCE, configure


def main():
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(SCRIPTS), str(SOURCE), str(ROOT)]
    from check_python_quality import require_visible_console

    require_visible_console()
    run = (ROOT / "Temp" / "prompt-catalog-routes" / str(time.time_ns())).resolve()
    users = Path(os.environ.get("SystemDrive", "C:") + "/Users")
    if not run.is_relative_to(ROOT) or run.is_relative_to(Path.home().resolve()) or run.is_relative_to(users):
        raise SystemExit("Use an application-owned location outside user profiles.")
    run.mkdir(parents=True, exist_ok=False)
    report = run / "routes.json"
    print(f"Evidence: {report}", flush=True)
    language = configure(run)
    from django.core.management import call_command
    from django.db import connections

    os.environ["CATALOG_ROUTE_REPORT"] = str(report)
    admission = "spanish_catalog_admission" if language == "es" else "catalog_admission"
    tests = [
        admission, "catalog_native_routes", "catalog_local_components", "compact_prompt_catalog",
        "available_directories", "user_creation_consumer", "wizard_intent_guards", "ask_execs_allowlist",
    ]
    try:
        require_visible_console()
        call_command("test", *["agent.test_" + name for name in tests], interactive=False, verbosity=1)
        results = json.loads(report.read_text(encoding="utf-8"))
        if not results or not all(row["passed"] for row in results):
            raise SystemExit("Incomplete catalog verification")
        print(f"PASS | {language.upper()} | {len(results)} routes | {report}", flush=True)
    finally:
        connections.close_all()


if __name__ == "__main__":
    main()
