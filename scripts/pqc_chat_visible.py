# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Real headed PQC chat/Exec Report checks against an existing isolated server.

No model, HTTP or WebSocket response is mocked. Only the normal chat UI launches
agents. Read-only SQLite rows and actual pool results corroborate the UI report.
Attach mode leaves the supplied server untouched. --start-server owns only the
passed ACP test runtime and stops its own server/descendants on completion.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import time
import urllib.request

import psutil
import yaml
from playwright.sync_api import expect, sync_playwright

import panel_search_title_visible as visible
from check_python_quality import require_visible_console
from prompt_flow_connections_visible import require_browser_foreground

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8001"
FIELDS = ("status", "success", "operation", "algorithm", "output_path",
          "public_key_path", "private_key_ref", "certificate_path", "key_id",
          "signature_valid", "trusted", "trust_status", "bytes_processed",
          "sha256", "message", "recipient_key_id", "certificate_serial")


def child_path(path, parent):
    resolved = Path(path).resolve()
    if not resolved.is_relative_to(parent.resolve()) or resolved == parent.resolve():
        raise ValueError("The supplied path must be inside the application-owned test tree.")
    return resolved


def load_runtime(runtime, credentials_path, *, start_server=False):
    allowed = ROOT / "Temp/pqc-agents-visible" if start_server else ROOT / "Temp"
    runtime = child_path(runtime, allowed)
    credentials_path = child_path(credentials_path, ROOT / "Temp")
    if not (runtime / "Tlamatini/manage.py").is_file():
        raise ValueError("An existing isolated source runtime is required.")
    config = json.loads((runtime / "Tlamatini/agent/config.json").read_text(encoding="utf-8-sig"))
    if config.get("django_port") != 8001:
        raise ValueError("The supplied runtime must use isolated port 8001.")
    if start_server and (config.get("mcp_system_server_port") != 8766 or
                         config.get("mcp_files_search_server_port") != 50052):
        raise ValueError("The supplied runtime must retain the ACP suite's isolated helper ports.")
    credentials = json.loads(credentials_path.read_text(encoding="utf-8"))
    if not credentials.get("username") or not credentials.get("password"):
        raise ValueError("The isolated login file must contain username and password.")
    database = runtime / "Tlamatini/db.sqlite3"
    if not database.is_file():
        raise ValueError("The isolated database is missing.")
    return runtime, database, credentials


def verify_isolation(runtime):
    listeners = [item for item in psutil.net_connections(kind="tcp")
                 if item.status == psutil.CONN_LISTEN and item.laddr.port == 8001]
    pids = {item.pid for item in listeners if item.pid is not None}
    if len(pids) != 1:
        raise ValueError("Exactly one identified port-8001 server must be running.")
    process = psutil.Process(next(iter(pids)))
    if Path(process.cwd()).resolve() != runtime or not any("manage.py" in part for part in process.cmdline()):
        raise ValueError("Port 8001 does not belong to the supplied isolated runtime.")
    server_env = process.environ()
    if Path(server_env.get("CONFIG_PATH", "")).resolve() != runtime / "Tlamatini/agent/config.json":
        raise ValueError("The port-8001 server must use its own isolated CONFIG_PATH.")
    if server_env.get("PYTHONNOUSERSITE") != "1":
        raise ValueError("Restart the isolated server with PYTHONNOUSERSITE=1 to use only carried dependencies.")
    return process.pid


class OwnedServer:
    """Retain process identities from our Popen handle; never kill by a reused PID."""

    def __init__(self, handle):
        self.handle = handle
        self.parent = psutil.Process(handle.pid)
        self.parent.create_time()
        self.children = {}

    def remember_children(self):
        if not self.parent.is_running():
            return
        try:
            for process in self.parent.children(recursive=True):
                self.children[(process.pid, process.create_time())] = process
        except psutil.NoSuchProcess:
            pass

    def stop(self):
        self.remember_children()
        processes = list(reversed(list(self.children.values()))) + [self.parent]
        active = []
        for process in processes:
            try:
                if process.is_running():
                    process.terminate()
                    active.append(process)
            except psutil.NoSuchProcess:
                pass
        _, remaining = psutil.wait_procs(active, timeout=10)
        for process in remaining:
            try:
                if process.is_running():
                    process.kill()
            except psutil.NoSuchProcess:
                pass
        if self.handle.poll() is None:
            self.handle.wait(timeout=10)
        print("Stopped only this harness's isolated server and recorded descendants.", flush=True)


def start_owned_server(runtime, scratch):
    occupied = visible.listeners()
    if any(port in occupied for port in (8001, 8766, 50052)):
        raise RuntimeError("An isolated test port is occupied; no existing server will be stopped.")
    visible.RUNTIME = runtime
    env = {**os.environ, "CONFIG_PATH": str(runtime / "Tlamatini/agent/config.json"),
           "TLAMATINI_SKIP_GPU_PERF": "1",
           "PYTHON_HOME": str(Path(sys.executable).parent), "PYTHONNOUSERSITE": "1",
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1",
           "TLAMATINI_TEMP": str(scratch), "TEMP": str(scratch), "TMP": str(scratch)}
    return OwnedServer(visible.start_server(env))


def wait_for_owned_server(owned, timeout=180):
    deadline = time.monotonic() + timeout
    next_progress = time.monotonic()
    while time.monotonic() < deadline:
        owned.remember_children()
        if owned.handle.poll() is not None:
            raise RuntimeError("The isolated server exited before becoming ready.")
        try:
            with urllib.request.urlopen(BASE, timeout=2) as response:
                if response.status == 200:
                    return
        except (OSError, TimeoutError):
            pass
        if time.monotonic() >= next_progress:
            print("Waiting for the owned isolated port-8001 server...", flush=True)
            next_progress = time.monotonic() + 10
        time.sleep(1)
    raise TimeoutError("The owned isolated server did not become ready.")


def runs(database, username):
    connection = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=5)
    connection.row_factory = sqlite3.Row
    try:
        rows = connection.execute(
            'SELECT r."runId", r."templateAgentDir", r."runtimeDir", r."logPath", '
            'r."status", r."exitCode" FROM agent_chatagentrun r '
            'LEFT JOIN auth_user u ON u.id = r.owner_id '
            'WHERE u.username = ? OR r.owner_id IS NULL', (username,)).fetchall()
        return {row["runId"]: dict(row) for row in rows}
    finally:
        connection.close()


def pool_result(row, runtime, key, expected):
    pool = runtime / "Tlamatini/agent/agents/pools/_chat_runs_"
    directory = child_path(row["runtimeDir"], pool)
    log_path = child_path(row["logPath"], directory)
    if not log_path.is_file():
        return None
    settings = yaml.safe_load((directory / "config.yaml").read_text(encoding="utf-8"))
    for name, value in expected.items():
        actual = settings.get(name)
        if name.endswith("_path") or name in {"output_dir", "private_key_ref", "issuer_private_key_ref"}:
            if not actual or Path(str(actual)).resolve() != Path(str(value)).resolve():
                return None
        elif actual != value:
            return None
    text = log_path.read_text(encoding="utf-8", errors="replace")
    blocks = re.findall(r"INI_SECTION_" + key.upper() + r"<<<\r?\n(.*?)>>>END_SECTION_" + key.upper(), text, re.S)
    if not blocks:
        return None
    result = {}
    for line in blocks[-1].splitlines():
        name, separator, value = line.partition(":")
        if separator and name.strip() in FIELDS:
            result[name.strip()] = value.strip()
    if not all(name in result for name in FIELDS):
        raise AssertionError("The wrapper's real pool result is missing structured fields.")
    return result


def set_toggles(page):
    # Real checkbox clicks invoke the product's normal listeners/persistence.
    for selector, state in (("#multi-turn-enabled", True), ("#acpx-enabled", False),
                            ("#exec-report-enabled", True), ("#internetEnabled", False),
                            ("#ask-execs-enabled", False)):
        control = page.locator(selector)
        expect(control).to_be_attached()
        if control.is_checked() != state:
            control.set_checked(state)
        if state:
            expect(control).to_be_checked()
        else:
            expect(control).not_to_be_checked()


def question(display, config, spanish):
    # The wrapper accepts comma-separated assignments with literal paths.
    assignments = ", ".join(name + "=" + json.dumps(
        Path(value).as_posix() if name.endswith(("_path", "_ref", "_dir")) else value,
        ensure_ascii=False) for name, value in config.items())
    tool = "chat_agent_" + display.lower()
    if spanish:
        return ("Prueba real autorizada en esta instalación aislada. Ejecuta " + tool +
                " con este request exacto: " + assignments +
                ". Espera su resultado usando chat_agent_run_wait si hace falta. "
                "Usa únicamente ese agente y sus herramientas de estado/espera/log. "
                "No escribas código ni ejecutes comandos. No cambies las rutas, no sobrescribas "
                "archivos y nunca muestres privadas. Muestra el resultado y su Exec Report.")
    return ("Authorized real check in this isolated installation. Invoke " + tool +
            " with this exact request: " + assignments +
            ". Wait for its result using chat_agent_run_wait when needed. "
            "Use only that agent and its status/wait/log management tools. "
            "Do not write code or execute commands. Keep the exact paths, never overwrite "
            "files and never expose private material. Show the result and its Exec Report.")


def exercise(page, database, username, runtime, display, config, timeout, spanish, owned=None):
    key = display.lower()
    require_browser_foreground(page)
    set_toggles(page)
    before = runs(database, username)
    tables = page.locator("#chat-log .message.bot-message .automated-message-execreport "
                          ".exec-report-table.exec-report-" + key)
    old_tables = tables.count()
    old_messages = page.locator("#chat-log .message.bot-message").count()
    prompt = question(display, config, spanish)
    page.locator("#chat-message-input").fill(prompt)
    page.locator("#chat-message-submit").click()
    deadline = time.monotonic() + timeout
    next_progress = time.monotonic()
    idle_since = None
    while time.monotonic() < deadline:
        page.wait_for_timeout(500)
        if owned is not None:
            owned.remember_children()
            if owned.handle.poll() is not None:
                raise RuntimeError("The owned isolated server exited during the chat check.")
        if time.monotonic() >= next_progress:
            print("Waiting for real " + display + " model dispatch and completion...", flush=True)
            next_progress = time.monotonic() + 15
        observed = runs(database, username)
        candidates = [row for run_id, row in observed.items()
                      if run_id not in before and row["templateAgentDir"] == key]
        succeeded = []
        refused = []
        for row in candidates:
            result = pool_result(row, runtime, key, config)
            if result:
                if result["success"].lower() == "true" and row["status"] == "completed" and row["exitCode"] == 0:
                    succeeded.append({"run_id": row["runId"], "result": result})
                elif row["status"] in {"completed", "failed", "stopped"}:
                    refused.append(result.get("message", "Operation did not succeed"))
        new_tables = tables.all()[old_tables:]
        report_rows = [table.inner_text() for table in new_tables]
        successful_report = any(table.locator(".exec-report-success:visible").count() for table in new_tables)
        idle = page.evaluate("""() => {
            const input = document.querySelector('#chat-message-input');
            return input && !input.readOnly && !document.querySelector('#wait-spinner');
        }""")
        new_messages = page.locator("#chat-log .message.bot-message").count() > old_messages
        if idle and new_messages:
            idle_since = idle_since or time.monotonic()
            if succeeded and successful_report:
                return {"agent": display, "success": True, "runs": succeeded,
                        "exec_report_rows": report_rows, "prior_refusals": refused}
            if time.monotonic() - idle_since >= 10:
                raise AssertionError(display + " finished without both a successful real pool run and its Exec Report.")
        else:
            idle_since = None
    raise TimeoutError(display + " did not complete its real model-dispatched check.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path)
    parser.add_argument("--credentials", required=True, type=Path,
                        help="Isolated login.json; credentials are never printed.")
    parser.add_argument("--start-server", action="store_true",
                        help="Start and own only the supplied Temp/pqc-agents-visible runtime.")
    parser.add_argument("--timeout", type=int, default=600, help="Seconds per real model prompt.")
    parser.add_argument("--hold", type=int, default=10, help="Seconds to keep the visible browser open at completion.")
    args = parser.parse_args()
    require_visible_console()
    os.environ["PYTHONNOUSERSITE"] = "1"
    runtime, database, credentials = load_runtime(
        args.runtime, args.credentials, start_server=args.start_server)
    out = ROOT / "Temp/pqc-chat-visible"
    out.mkdir(parents=True, exist_ok=True)
    run_dir = out / ("run-" + str(time.time_ns()))
    run_dir.mkdir()
    scratch = run_dir / "scratch"
    scratch.mkdir()
    for variable in ("TEMP", "TMP", "TLAMATINI_TEMP"):
        os.environ[variable] = str(scratch)
    visible.OUT = out
    visible.visibility_gate("console")
    report = {"runtime": str(runtime), "base_url": BASE, "server_pid": None, "started_server": args.start_server,
              "run_directory": str(run_dir), "checks": [], "success": False,
              "mode": "real model, normal login, real wrappers, Exec Report, read-only DB evidence"}
    (out / "latest-run.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    artifacts = run_dir / "artifacts"
    artifacts.mkdir()
    content = artifacts / "message.txt"
    content.write_bytes("Tlamatini PQC live chat — Ángela\r\n".encode("utf-8") + bytes(range(256)))
    public_kem = artifacts / "kem.public.pem"
    private_kem = artifacts / "kem.private.p8.dpapi"
    public_dsa = artifacts / "dsa.public.pem"
    private_dsa = artifacts / "dsa.private.p8.dpapi"
    encrypted, recovered = artifacts / "message.cms", artifacts / "recovered.bin"
    signature, certificate = artifacts / "message.p7s", artifacts / "root.pem"
    cases = [
        ("KyberKeyGen", {"key_type": "ML-KEM-1024", "output_dir": str(artifacts), "key_label": "kem"}, [public_kem, private_kem]),
        ("KyberKeyGen", {"key_type": "ML-DSA-87", "output_dir": str(artifacts), "key_label": "dsa"}, [public_dsa, private_dsa]),
        ("KyberEncryptor", {"input_path": str(content), "recipient_public_key_path": str(public_kem), "output_path": str(encrypted)}, [encrypted]),
        ("KyberDecryptor", {"input_path": str(encrypted), "private_key_ref": str(private_kem), "output_path": str(recovered)}, [recovered]),
        ("KyberSigner", {"input_path": str(content), "private_key_ref": str(private_dsa), "output_path": str(signature)}, [signature]),
        ("KyberVerifSign", {"input_path": str(content), "signature_path": str(signature), "public_key_path": str(public_dsa)}, []),
        ("KyberCertIssuer", {"action": "self_signed_ca", "issuer_private_key_ref": str(private_dsa), "common_name": "Tlamatini PQC Chat Test Root", "validity_days": 2, "output_path": str(certificate)}, [certificate]),
    ]
    context, page, owned, original_discovery = None, None, None, None
    try:
        if args.start_server:
            original_discovery = visible.read_discovery()
            owned = start_owned_server(runtime, scratch)
            wait_for_owned_server(owned)
            visible.restore_discovery(original_discovery)
        report["server_pid"] = verify_isolation(runtime)
        with sync_playwright() as playwright:
            context = playwright.chromium.launch_persistent_context(
                str(run_dir / "chrome"), channel="chrome", headless=False,
                no_viewport=True, chromium_sandbox=True, slow_mo=100,
                args=["--start-maximized"])
            page = context.pages[0]
            page.bring_to_front()
            page.goto(BASE, wait_until="domcontentloaded")
            page.wait_for_timeout(1500)
            visible.visibility_gate("browser", page)
            require_browser_foreground(page)
            page.goto(BASE, wait_until="domcontentloaded")
            page.locator("#id_username").fill(credentials["username"])
            page.locator("#id_password").fill(credentials["password"])
            page.locator('form button[type="submit"]').click()
            page.goto(BASE + "/agent/agent/", wait_until="domcontentloaded")
            page.wait_for_load_state("load", timeout=120000)
            expect(page.locator("#chat-log .message.bot-message").filter(
                has_text=re.compile(r"You can start chatting|Ya puedes empezar a platicar", re.I)
            ).last).to_be_visible(timeout=120000)
            expect(page.locator("#chat-message-input")).to_be_editable(timeout=120000)
            set_toggles(page)
            require_browser_foreground(page)
            page.locator("#prompts-catalog").click()
            search = page.locator("#prompt-search-input")
            expect(search).to_be_visible()
            names = sorted({display for display, _, _ in cases})
            for name in names:
                card = page.locator('#tools-body .prompt-card[data-full-content*="chat_agent_' +
                                    name.lower() + '"]')
                expect(card).to_have_count(1, timeout=30000)
                search.fill(name)
                expect(card).to_be_visible()
            report["catalog"] = names
            visible.photograph("chat-catalog")
            print("PASS: Six catalog prompts found by agent name", flush=True)
            search.fill("")
            page.keyboard.press("Escape")
            expect(page.locator("#modal")).to_be_hidden()
            for index, (display, config, outputs) in enumerate(cases, 1):
                print("PQC CHAT " + str(index) + "/7: " + display, flush=True)
                evidence = exercise(page, database, credentials["username"], runtime,
                                    display, config, args.timeout, ROOT.name.endswith("Spanish"), owned)
                for output in outputs:
                    if not output.is_file() or output.stat().st_size == 0:
                        raise AssertionError(display + " did not create the required new artifact.")
                if display == "KyberDecryptor":
                    if recovered.read_bytes() != content.read_bytes():
                        raise AssertionError("Recovered content differs from the original.")
                    evidence["roundtrip_sha256"] = hashlib.sha256(recovered.read_bytes()).hexdigest()
                if display == "KyberVerifSign":
                    actual = evidence["runs"][-1]["result"]
                    if actual["signature_valid"].lower() != "true" or actual["trusted"].lower() != "false":
                        raise AssertionError("Bare-key signature verification must be valid without claiming CA trust.")
                if display == "KyberCertIssuer":
                    from cryptography import x509
                    cert = x509.load_pem_x509_certificate(certificate.read_bytes())
                    cert.verify_directly_issued_by(cert)
                report["checks"].append(evidence)
                require_browser_foreground(page)
                visible.photograph("chat-" + str(index) + "-" + display.lower())
                (run_dir / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
                print("PASS: " + display + " real wrapper, pool result and visible Exec Report", flush=True)
            report["success"] = True
            page.wait_for_timeout(max(0, min(args.hold, 60)) * 1000)
    except Exception as error:
        safe_error = str(error).replace(str(credentials["password"]), "[redacted]")
        report["error"] = type(error).__name__ + ": " + safe_error
        print("PQC CHAT FAILED: " + report["error"], flush=True)
        if page is not None:
            try:
                visible.photograph("chat-failure")
            except Exception:
                pass
    finally:
        if context is not None:
            try:
                context.close()
            except Exception:
                pass
        if owned is not None:
            try:
                owned.stop()
            except Exception as error:
                report["success"] = False
                report["cleanup_error"] = type(error).__name__ + ": " + str(error)
            finally:
                try:
                    visible.restore_discovery(original_discovery)
                except Exception as error:
                    report["success"] = False
                    report["discovery_restore_error"] = type(error).__name__ + ": " + str(error)
        (run_dir / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        (out / "latest-run.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("PQC CHAT EVIDENCE: " + str(run_dir / "summary.json"), flush=True)
    return 0 if report["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
