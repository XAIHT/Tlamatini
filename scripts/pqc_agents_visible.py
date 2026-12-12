# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Permanent, real ACP/Parametrizer/PQC checks in visible Chrome.

Run from a verified foreground PowerShell -NoExit console with the repository's
carried Python. The console and browser pause at Shoter verification gates under
Temp/pqc-agents-visible. This uses a fresh isolated database, real endpoints and
real pool subprocesses. No HTTP/WebSocket mocking, fake signatures or UI state
injection occurs. Existing user databases and files are never opened for writes.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import time
import traceback
import urllib.request

from playwright.sync_api import expect, sync_playwright

import panel_search_title_visible as visible
from prompt_flow_connections_visible import require_browser_foreground

ROOT = Path(__file__).resolve().parents[1]
NAMES_ONLY = "--names-only" in sys.argv
OUT = ROOT / ("Temp/pqc-generator-names" if NAMES_ONLY else "Temp/pqc-agents-visible")
NAMES = ("KyberKeyGen", "KyberEncryptor", "KyberDecryptor", "KyberSigner",
         "KyberVerifSign", "KyberCertIssuer")
FIELDS = ("status", "success", "operation", "algorithm", "output_path",
          "public_key_path", "private_key_ref", "certificate_path", "key_id",
          "signature_valid", "trusted", "trust_status", "bytes_processed",
          "sha256", "message", "recipient_key_id", "certificate_serial")


def wait_for(page, predicate, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        page.wait_for_timeout(250)
    raise AssertionError("Timed out waiting for a real ACP result")


def dismiss(page):
    for _ in range(6):
        if not page.locator(".ui-dialog:visible").count():
            return
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)


def confirm(page):
    button = page.locator(".ui-dialog:visible button").filter(
        has_text=re.compile(r"^(Continue!?|Continuar!?|Yes|Sí|OK|Aceptar|Run|Ejecutar)$"))
    if button.count():
        button.last.click()


def config(page, node):
    return page.evaluate("""async id => {
        const response = await fetch('/agent/load_agent_config/' + id + '/',
            {headers: getHeaders(), credentials: 'same-origin', cache: 'no-store'});
        if (!response.ok) throw new Error('Configuration read: ' + response.status);
        return response.json();
    }""", node)


def mapping_data(page, node):
    return page.evaluate("""async id => {
        const response = await fetch('/agent/get_parametrizer_dialog_data/' + id + '/',
            {headers: getHeaders(), credentials: 'same-origin', cache: 'no-store'});
        return response.json();
    }""", node)


def pool_file(name, filename):
    matches = list((visible.RUNTIME / "Tlamatini/agent/agents/pools").glob(
        "*/" + name + "/" + filename))
    if len(matches) != 1:
        return None
    return matches[0]


def result_for(name):
    path = pool_file(name + "_1", name + "_1.log")
    if path is None or not path.is_file():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    matches = re.findall(
        r"INI_SECTION_" + name.upper() + r"<<<\r?\n(.*?)>>>END_SECTION_" + name.upper(),
        text, re.S)
    if not matches:
        return None
    result = {}
    for line in matches[-1].splitlines():
        key, sep, value = line.partition(":")
        if sep:
            result[key.strip()] = value.strip()
    assert set(FIELDS) <= result.keys(), (name, "Missing output fields", result)
    return result


def graph(name, values):
    key = name.lower()
    return {
        "schemaVersion": 2,
        "nodes": [
            {"id": "starter-1", "text": "Starter", "left": "80px", "top": "100px"},
            {"id": key + "-1", "text": name, "left": "360px", "top": "100px",
             "configData": values},
            {"id": "ender-1", "text": "Ender", "left": "650px", "top": "100px"},
        ],
        "connections": [
            {"sourceIndex": 0, "targetIndex": 1, "sourceId": "starter-1",
             "targetId": key + "-1", "inputSlot": 0, "outputSlot": 0},
            {"sourceIndex": 1, "targetIndex": 2, "sourceId": key + "-1",
             "targetId": "ender-1", "inputSlot": 0, "outputSlot": 0},
        ],
        "artifacts": {},
    }


def open_file_menu(page):
    dropdown = page.locator("#file-dropdown")
    if not dropdown.is_visible():
        page.locator('.navbar-toggler[data-bs-target="#navbarMenu"]').click()
        expect(page.locator("#navbarMenu")).to_have_class(re.compile(r"\bshow\b"))
    dropdown.click()


def close_flow(page):
    require_browser_foreground(page)
    dismiss(page)
    if page.locator("#btn-stop").is_enabled():
        page.locator("#btn-stop").click()
        confirm(page)
        wait_for(page, lambda: not page.locator("#btn-stop").is_enabled())
        dismiss(page)
    open_file_menu(page)
    page.locator("#file-close-button").click()
    page.wait_for_timeout(300)
    confirm(page)
    expect(page.locator("#canvas-content .canvas-item")).to_have_count(0, timeout=30000)


def open_flow(page, path, count):
    if page.locator("#canvas-content .canvas-item").count():
        close_flow(page)
    open_file_menu(page)
    with page.expect_file_chooser() as chooser:
        page.locator("#file-open-button").click()
    chooser.value.set_files(str(path))
    expect(page.locator("#canvas-content .canvas-item")).to_have_count(count, timeout=30000)
    dismiss(page)


def run_current(page, key):
    require_browser_foreground(page)
    with page.expect_response(lambda response: "/execute_starter_agent/" in response.url,
                              timeout=60000) as response:
        page.locator("#btn-start").click()
        page.wait_for_timeout(300)
        confirm(page)
    started = response.value.json()
    assert started.get("success"), started
    page.wait_for_timeout(400)
    dismiss(page)
    result = wait_for(page, lambda: result_for(key), timeout=120)
    wait_for(page, lambda: not page.locator("#btn-stop").is_enabled(), timeout=120)
    dismiss(page)
    return result


def run_agent(page, name, values, case):
    path = OUT / (case + ".flw")
    path.write_text(json.dumps(graph(name, values), indent=2), encoding="utf-8")
    open_flow(page, path, 3)
    served = config(page, name.lower() + "-1")
    for key, value in values.items():
        assert served.get(key) == value, (name, key, served)
    return run_current(page, name.lower())


def configure(page, node, values):
    require_browser_foreground(page)
    page.locator("#" + node).dblclick()
    expect(page.locator("#canvas-item-dialog-message")).to_be_visible()
    for key, value in values.items():
        editor = page.locator('#canvas-item-dialog-message [data-key="' + key + '"]')
        expect(editor).to_be_visible()
        if isinstance(value, bool):
            editor.set_checked(value)
        else:
            editor.fill(str(value))
    page.locator(".ui-dialog:visible .ui-dialog-buttonpane button").filter(
        has_text=re.compile(r"^(Save|Guardar)$")).click()
    expect(page.locator("#deployment-result-dialog")).to_be_visible(timeout=30000)
    dismiss(page)
    wait_for(page, lambda: all(config(page, node).get(k) == v for k, v in values.items()))


def drop(page, name, x, y):
    require_browser_foreground(page)
    page.locator("#acp-agent-search").fill(name)
    tile = page.locator('#agents-list .agent-tool-item[data-content="' + name + '"]')
    expect(tile).to_be_visible()
    tile.drag_to(page.locator("#submonitor-container"),
                 target_position={"x": x, "y": y}, force=True)
    page.locator("#acp-agent-search").fill("")
    node = name.lower() + "-1"
    expect(page.locator("#" + node)).to_be_visible()
    wait_for(page, lambda: config(page, node))
    return node


def wire(page, source, target):
    require_browser_foreground(page)
    outgoing = page.locator("#" + source + " .output-triangle").first
    incoming = page.locator("#" + target + " .input-triangle").first
    outgoing.scroll_into_view_if_needed()
    a, b = outgoing.bounding_box(), incoming.bounding_box()
    assert a and b, "Both real connectors must be visible"
    page.mouse.move(a["x"] + a["width"] / 2, a["y"] + a["height"] / 2)
    page.mouse.down()
    page.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2, steps=12)
    page.mouse.up()
    expected = target.replace("-", "_")
    wait_for(page, lambda: expected in config(page, source).get("target_agents", []))


def success(result):
    assert result.get("success", "").lower() == "true", result


def check_generator_import(page, artifacts, checkpoint):
    """Exercise the old saved spelling and both current identities, without generating legacy keys."""
    current = 'KyberKeyGen'
    legacy = 'LegacyBufferKeys'
    for name in (*NAMES, legacy):
        tile = page.locator(f'#agents-list .agent-tool-item[data-content="{name}"]')
        expect(tile).to_have_count(1)
        assert len(tile.get_attribute('data-agent-purpose') or '') > 30
    expect(page.locator('#agents-list [data-content="Kyber-KeyGen"]')).to_have_count(0)
    checkpoint('palette-has-six-and-distinct-legacy-generator')
    original = artifacts / 'earlier.flw'
    flow = {'schemaVersion': 2, 'nodes': [
        {'text': 'Kyber-KeyGen', 'id': 'kyber-keygen-7', 'left': '100px', 'top': '130px',
         'configData': {'kyber_variant': 'kyber-768', 'source_agents': [], 'target_agents': []}},
        {'text': current, 'id': 'kyberkeygen-7', 'left': '380px', 'top': '130px',
         'configData': {'key_type': 'ML-DSA-87', 'key_label': 'kyber_keygen_7',
                        'output_dir': str(artifacts), 'source_agents': [], 'target_agents': []}},
    ], 'connections': []}
    original.write_text(json.dumps(flow), encoding='utf-8')

    def verify():
        for node, name in [('legacybufferkeys-7', legacy), ('kyberkeygen-7', current)]:
            item = page.locator('#' + node)
            expect(item).to_have_attribute('data-agent-name', name)
            expect(item).to_have_class(re.compile(r'\b' + name.lower() + r'-agent\b'))
        old = config(page, 'legacybufferkeys-7')
        new = config(page, 'kyberkeygen-7')
        assert old['kyber_variant'] == 'kyber-768' and 'key_type' not in old
        assert new['key_type'] == 'ML-DSA-87' and new['key_label'] == 'kyber_keygen_7'
        assert 'kyber_variant' not in new

    open_flow(page, original, 2)
    verify()
    checkpoint('old-flow-opens-with-two-distinct-generators')
    open_file_menu(page)
    page.once('dialog', lambda dialog: dialog.accept('migrated.flw'))
    with page.expect_download() as download:
        page.locator('#save-as-button').click()
    saved = artifacts / 'migrated.flw'
    download.value.save_as(saved)
    saved_nodes = json.loads(saved.read_text(encoding='utf-8'))['nodes']
    assert {node['text'] for node in saved_nodes} == {current, legacy}
    assert json.loads(original.read_text(encoding='utf-8')) == flow
    open_flow(page, saved, 2)
    verify()
    checkpoint('save-and-reopen-keeps-both-identities')


def main():
    if any("headless" in value for value in sys.argv):
        raise SystemExit("Headless execution is forbidden.")
    OUT.mkdir(parents=True, exist_ok=True)
    visible.OUT = OUT
    # A new directory per run means every migration and first-run state is real.
    visible.RUNTIME = OUT / ("runtime-" + str(time.time_ns()))
    os.environ["TLAMATINI_TEMP"] = str(OUT / "scratch")
    os.environ["TEMP"] = os.environ["TLAMATINI_TEMP"]
    os.environ["TMP"] = os.environ["TLAMATINI_TEMP"]
    Path(os.environ["TLAMATINI_TEMP"]).mkdir(exist_ok=True)
    visible.visibility_gate("console")
    before = visible.listeners()
    if any(port in before for port in (8001, 8766, 50052)):
        raise SystemExit("Test ports are occupied; no existing server will be stopped.")
    original = visible.read_discovery()
    credentials = {"username": "pqc-check", "password": secrets.token_urlsafe(32)}
    (OUT / "login.json").write_text(json.dumps(credentials), encoding="utf-8")
    server, context = None, None
    results, errors = [], []
    outcome = 1
    try:
        env, credentials = visible.prepare_runtime()
        env.update(PYTHON_HOME=str(Path(sys.executable).parent),
                   TLAMATINI_SKIP_GPU_PERF="1",
                   TLAMATINI_TEMP=str(OUT / "scratch"), TEMP=str(OUT / "scratch"),
                   TMP=str(OUT / "scratch"))
        for filename in ("agents_descriptions.md", "README.md"):
            shutil.copy2(ROOT / filename, visible.RUNTIME / filename)
        subprocess.run([sys.executable, "Tlamatini/manage.py", "collectstatic", "--noinput"],
                       cwd=visible.RUNTIME, env=env, check=True)
        server = visible.start_server(env)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if server.poll() is not None:
                raise RuntimeError("The isolated server exited")
            try:
                with urllib.request.urlopen(visible.BASE, timeout=2) as response:
                    if response.status == 200:
                        break
            except (OSError, TimeoutError):
                time.sleep(1)
        else:
            raise TimeoutError("The isolated server did not become ready")
        visible.restore_discovery(original)
        artifacts = OUT / ("artifacts-" + str(time.time_ns()))
        artifacts.mkdir()
        plaintext = artifacts / "message.txt"
        plaintext.write_bytes("PQC regression fixture — Ángela\r\n".encode("utf-8") + bytes(range(256)))
        with sync_playwright() as playwright:
            context = playwright.chromium.launch_persistent_context(
                str(OUT / ("chrome-" + str(time.time_ns()))), channel="chrome",
                headless=False, no_viewport=True, chromium_sandbox=True,
                slow_mo=100, accept_downloads=True, args=["--start-maximized"])
            page = context.pages[0]
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(visible.BASE)
            page.bring_to_front()
            page.wait_for_timeout(1500)
            visible.visibility_gate("browser", page)
            require_browser_foreground(page)
            page.goto(visible.BASE + "/agent/agentic_control_panel/")
            if page.locator("#id_username").is_visible():
                page.locator("#id_username").fill(credentials["username"])
                page.locator("#id_password").fill(credentials["password"])
                page.locator('button[type="submit"], input[type="submit"]').first.click()
                page.goto(visible.BASE + "/agent/agentic_control_panel/")
            credentials.clear()
            expect(page.locator("#agents-list")).to_have_attribute("aria-busy", "false", timeout=60000)

            def checkpoint(name, detail=None):
                page.bring_to_front()
                page.wait_for_timeout(300)
                require_browser_foreground(page)
                visible.photograph(name)
                results.append({"name": name, "status": "passed", "detail": detail,
                                "screenshot": name + ".png"})
                (OUT / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
                print("PASS:", name, flush=True)

            if NAMES_ONLY:
                check_generator_import(page, artifacts, checkpoint)
                assert not errors, errors
                page.wait_for_timeout(5000)
                context.close()
                context = None
                outcome = 0
                return outcome

            gradients = []
            for index, name in enumerate(NAMES):
                tile = page.locator('#agents-list .agent-tool-item[data-content="' + name + '"]')
                expect(tile).to_have_count(1)
                purpose = tile.get_attribute("data-agent-purpose") or ""
                assert len(purpose) > 30, (name, purpose)
                gradients.append(tile.locator(".agent-tool-icon").evaluate(
                    "node => getComputedStyle(node).backgroundImage"))
                node = drop(page, name, 130 + (index % 3) * 240, 130 + (index // 3) * 180)
                assert page.locator("#" + node + " .input-triangle").count()
                assert page.locator("#" + node + " .output-triangle").count()
                defaults = config(page, node)
                page.locator("#" + node).dblclick()
                expect(page.locator("#canvas-item-dialog-message")).to_be_visible()
                keys = page.locator("#canvas-item-dialog-message [data-key]").evaluate_all(
                    "nodes => nodes.map(node => node.dataset.key)")
                assert set(defaults) - {"source_agents", "target_agents"} <= set(keys), (name, keys)
                dismiss(page)
                field = "key_label" if name == "KyberKeyGen" else "signature_path" if name == "KyberVerifSign" else "output_path"
                value = "canvas-label" if field == "key_label" else str(artifacts / (name + ".test"))
                configure(page, node, {field: value})
                checkpoint("palette-config-" + name)
            assert all("gradient" in gradient for gradient in gradients)
            assert len(set(gradients)) == len(NAMES), "Each new agent needs a distinct gradient"
            page.locator("#kyberverifsign-1").click()
            page.locator("#acp-delete").click()
            expect(page.locator("#kyberverifsign-1")).to_have_count(0)
            page.locator("#acp-undo").click()
            expect(page.locator("#kyberverifsign-1")).to_have_count(1)
            assert config(page, "kyberverifsign-1")["signature_path"] == str(artifacts / "KyberVerifSign.test")
            checkpoint("delete-undo-preserves-configuration")

            close_flow(page)
            for name, x, y in (("Starter", 100, 110), ("KyberKeyGen", 340, 110),
                               ("Parametrizer", 580, 110), ("KyberEncryptor", 580, 310),
                               ("Ender", 340, 310)):
                drop(page, name, x, y)
            configure(page, "kyberkeygen-1", {"output_dir": str(artifacts / "kem"), "key_label": "kem"})
            encrypted = artifacts / "encrypted.cms"
            configure(page, "kyberencryptor-1", {"input_path": str(plaintext), "output_path": str(encrypted)})
            for a, b in (("starter-1", "kyberkeygen-1"), ("kyberkeygen-1", "parametrizer-1"),
                         ("parametrizer-1", "kyberencryptor-1"), ("kyberencryptor-1", "ender-1")):
                wire(page, a, b)
            page.locator("#parametrizer-1").dblclick()
            expect(page.locator("#parametrizer-dialog")).to_be_visible()
            for field in FIELDS:
                expect(page.locator('.parametrizer-source-item[data-field="' + field + '"]')).to_have_count(1)
            page.locator('.parametrizer-source-item[data-field="public_key_path"]').click()
            page.locator('.parametrizer-target-item[data-param="recipient_public_key_path"]').click()
            page.locator("#parametrizer-dialog button").filter(
                has_text=re.compile(r"^(Save Mappings|Guardar mapeos|Guardar asignaciones)$")).click()
            expect(page.locator("#parametrizer-dialog")).to_have_count(0)
            mapping = mapping_data(page, "parametrizer-1")
            assert mapping["success"] and any(m["source_field"] == "public_key_path" and
                m["target_param"] == "recipient_public_key_path" for m in mapping["existing_mappings"]), mapping
            checkpoint("parametrizer-real-field-selection-and-save")
            open_file_menu(page)
            page.once("dialog", lambda dialog: dialog.accept("pqc-mapping.flw"))
            with page.expect_download() as download:
                page.locator("#save-as-button").click()
            saved = artifacts / "pqc-mapping.flw"
            download.value.save_as(saved)
            saved_graph = json.loads(saved.read_text(encoding="utf-8"))
            assert len(saved_graph["nodes"]) == 5 and len(saved_graph["connections"]) == 4
            open_flow(page, saved, 5)
            mapping = mapping_data(page, "parametrizer-1")
            assert mapping["existing_mappings"][0]["source_field"] == "public_key_path", mapping
            checkpoint("saved-flow-restores-connections-and-parametrizer")
            enc = run_current(page, "kyberencryptor")
            success(enc)
            kem = result_for("kyberkeygen")
            success(kem)
            assert encrypted.is_file()
            checkpoint("real-keygen-parametrizer-encryption", {"algorithm": enc["algorithm"]})
            decrypted = artifacts / "decrypted.txt"
            dec = run_agent(page, "KyberDecryptor", {"input_path": str(encrypted),
                "private_key_ref": kem["private_key_ref"], "output_path": str(decrypted)}, "decrypt")
            success(dec)
            assert plaintext.read_bytes() == decrypted.read_bytes()
            checkpoint("real-decryption-byte-for-byte", {"sha256": hashlib.sha256(decrypted.read_bytes()).hexdigest()})
            dsa = run_agent(page, "KyberKeyGen", {"key_type": "ML-DSA-87",
                "output_dir": str(artifacts / "dsa"), "key_label": "dsa"}, "signing-key")
            success(dsa)
            signature = artifacts / "message.p7s"
            sig = run_agent(page, "KyberSigner", {"input_path": str(plaintext),
                "private_key_ref": dsa["private_key_ref"], "output_path": str(signature)}, "sign")
            success(sig)
            verify = run_agent(page, "KyberVerifSign", {"input_path": str(plaintext),
                "signature_path": str(signature), "public_key_path": dsa["public_key_path"]}, "verify")
            success(verify)
            assert verify["signature_valid"].lower() == "true" and verify["trusted"].lower() == "false", verify
            checkpoint("real-signature-validity-separate-from-trust")
            damaged = artifacts / "changed.txt"
            damaged.write_bytes(plaintext.read_bytes() + b"changed")
            invalid = run_agent(page, "KyberVerifSign", {"input_path": str(damaged),
                "signature_path": str(signature), "public_key_path": dsa["public_key_path"]}, "invalid")
            assert invalid["signature_valid"].lower() == "false", invalid
            checkpoint("real-tampered-content-rejected")
            certificate = artifacts / "root.pem"
            cert = run_agent(page, "KyberCertIssuer", {"action": "self_signed_ca",
                "issuer_private_key_ref": dsa["private_key_ref"], "common_name": "PQC visible test CA",
                "validity_days": 2, "output_path": str(certificate)}, "certificate")
            success(cert)
            assert certificate.is_file() and "BEGIN CERTIFICATE" in certificate.read_text(encoding="ascii")
            checkpoint("real-certificate-issued-without-installing-trust")
            leaf_key = run_agent(page, "KyberKeyGen", {"key_type": "ML-DSA-87",
                "output_dir": str(artifacts / "leaf"), "key_label": "leaf"}, "leaf-key")
            success(leaf_key)
            leaf_certificate = artifacts / "signer.pem"
            leaf = run_agent(page, "KyberCertIssuer", {"action": "issue",
                "issuer_private_key_ref": dsa["private_key_ref"],
                "issuer_certificate_path": str(certificate),
                "subject_public_key_path": leaf_key["public_key_path"],
                "common_name": "PQC visible signer", "validity_days": 1,
                "output_path": str(leaf_certificate)}, "leaf-certificate")
            success(leaf)
            certified_signature = artifacts / "certified-message.p7s"
            signed_leaf = run_agent(page, "KyberSigner", {"input_path": str(plaintext),
                "private_key_ref": leaf_key["private_key_ref"],
                "signer_certificate_path": str(leaf_certificate),
                "output_path": str(certified_signature)}, "certified-signature")
            success(signed_leaf)
            trusted = run_agent(page, "KyberVerifSign", {"input_path": str(plaintext),
                "signature_path": str(certified_signature),
                "trusted_ca_path": str(certificate)}, "trusted-verification")
            success(trusted)
            assert trusted["signature_valid"].lower() == "true" and trusted["trusted"].lower() == "true", trusted
            checkpoint("explicit-root-leaf-certificate-and-trusted-signature")
            kem_certificate = artifacts / "recipient.pem"
            recipient = run_agent(page, "KyberCertIssuer", {"action": "issue",
                "issuer_private_key_ref": dsa["private_key_ref"],
                "issuer_certificate_path": str(certificate),
                "subject_public_key_path": kem["public_key_path"],
                "common_name": "PQC visible recipient", "validity_days": 1,
                "output_path": str(kem_certificate)}, "recipient-certificate")
            success(recipient)
            certified_encrypted = artifacts / "certificate-encrypted.cms"
            encrypted_leaf = run_agent(page, "KyberEncryptor", {"input_path": str(plaintext),
                "recipient_certificate_path": str(kem_certificate),
                "trusted_ca_path": str(certificate),
                "output_path": str(certified_encrypted)}, "certificate-encryption")
            success(encrypted_leaf)
            certified_decrypted = artifacts / "certificate-decrypted.txt"
            decrypted_leaf = run_agent(page, "KyberDecryptor", {"input_path": str(certified_encrypted),
                "private_key_ref": kem["private_key_ref"],
                "output_path": str(certified_decrypted)}, "certificate-decryption")
            success(decrypted_leaf)
            assert certified_decrypted.read_bytes() == plaintext.read_bytes()
            checkpoint("ml-kem-certificate-encryption-and-authenticated-decryption")
            corrupted = artifacts / "tampered.cms"
            tampered_bytes = bytearray(certified_encrypted.read_bytes())
            tampered_bytes[-1] ^= 1
            corrupted.write_bytes(tampered_bytes)
            refused_output = artifacts / "must-not-exist.txt"
            refused = run_agent(page, "KyberDecryptor", {"input_path": str(corrupted),
                "private_key_ref": kem["private_key_ref"],
                "output_path": str(refused_output)}, "tampered-ciphertext")
            assert refused["success"].lower() == "false" and not refused_output.exists(), refused
            checkpoint("tampered-ciphertext-releases-no-plaintext")
            assert not errors, errors
            checkpoint("all-six-agents-without-browser-errors")
            page.wait_for_timeout(10000)
            context.close()
            context = None
        outcome = 0
    except Exception:
        traceback.print_exc()
        visible.photograph("failure")
    finally:
        if context:
            try:
                context.close()
            except Exception as error:
                print("Browser already stopped during failure cleanup:", error, flush=True)
        # The full suite hands its isolated login to pqc_chat_visible.py.
        if NAMES_ONLY:
            (OUT / "login.json").unlink(missing_ok=True)
        visible.stop_server(server)
        visible.restore_discovery(original)
        after = visible.listeners()
        if after.get(8000) != before.get(8000) or any(port in after for port in (8001, 8766, 50052)):
            outcome = 1
        (OUT / "summary.json").write_text(json.dumps({
            "exit_code": outcome, "checks": results, "browser_errors": errors,
            "before_ports": before, "after_ports": after,
            "mode": "isolated source; visible Chrome; real pool agents",
            "mocked_transports": False}, indent=2), encoding="utf-8")
        print("PQC VISIBLE EXIT CODE:", outcome, flush=True)
        if NAMES_ONLY and outcome:
            raise SystemExit(outcome)
    return outcome


if __name__ == "__main__":
    raise SystemExit(main())
