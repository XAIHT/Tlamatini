# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Verify the migrated prompt catalog in visible Google Chrome.

Run python scripts/prompt_catalog_visible.py in a verified foreground terminal.
Inspect browser-waiting.png and confirm the foreground window with browser.confirmed
inside the printed run directory. The test inserts drafts without sending chat.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import secrets
import re
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Tlamatini"
SCRIPTS = ROOT / "scripts"
LIST = "/agent/list_prompts/"
CHAT = "/agent/agent/"
FIELDS = re.compile(r"\[\[.*?\]\]|\{\{.*?\}\}", re.DOTALL)


def log(message):
    print(message, flush=True)


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def scratch(run):
    # Settings also pins the application Temp root on import. Reapply the
    # narrower run directory before loading apps or spawning any child.
    for key in ("TEMP", "TMP", "TMPDIR", "TLAMATINI_TEMP", "SQLITE_TMPDIR"):
        os.environ[key] = str(run)
    tempfile.tempdir = str(run)
    os.environ["TLAMATINI_CONTACTS"] = str(run / "contacts.json")
    os.environ["TLAMATINI_TEMPLATES"] = str(run / "Templates")


def configure(run):
    scratch(run)
    config = run / "config.json"
    save(config, {"ollama_base_url": "http://127.0.0.1:0"})
    os.environ.update(CONFIG_PATH=str(config), DJANGO_SETTINGS_MODULE="tlamatini.settings",
                      PYTHONDONTWRITEBYTECODE="1")
    # Keep the management-command startup path even when hosting WSGI.
    # No model, MCP, remote controller or service discovery startup.
    sys.argv = ["manage.py", "migrate"]
    import django
    import tlamatini.settings as settings

    scratch(run)
    db = run / "catalog.sqlite3"
    if db.exists() or settings.DATABASES["default"]["ENGINE"] != "django.db.backends.sqlite3":
        raise RuntimeError("Expected a new isolated SQLite database.")
    settings.DATABASES["default"]["NAME"] = db
    settings.SECRET_KEY = secrets.token_urlsafe(48)
    settings.LOGGING_CONFIG = None
    settings.ALLOWED_HOSTS = ["127.0.0.1"]
    settings.FILE_UPLOAD_TEMP_DIR = str(run)
    settings.STATIC_ROOT = run / "staticfiles"
    settings.STATIC_ROOT.mkdir()
    django.setup()
    from django.db import connection

    if Path(connection.settings_dict["NAME"]).resolve() != db:
        raise RuntimeError("Refusing to migrate a database outside this run.")
    return settings.LANGUAGE_CODE.split("-")[0]


def rows():
    from agent.models import Prompt

    return {p["idPrompt"]: p for p in Prompt.objects.order_by("idPrompt").values()}


def migrated_catalog(language):
    from check_python_quality import require_visible_console
    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    from django.test import Client

    prior = {"en": "0228_legacy_buffer_keys", "es": "0230_legacy_buffer_keys"}[language]
    require_visible_console()
    log(f"{language.upper()} | Migrating an empty test database through {prior}")
    call_command("migrate", "agent", prior, interactive=False, verbosity=0, skip_checks=True)
    before = rows()
    require_visible_console()
    log("Applying remaining migrations and reading the authenticated prompt endpoint")
    call_command("migrate", interactive=False, verbosity=0, skip_checks=True)
    after = rows()
    credentials = {"username": "catalog-" + secrets.token_hex(6), "password": secrets.token_urlsafe(32)}
    get_user_model().objects.create_user(**credentials)
    client = Client(HTTP_HOST="127.0.0.1")
    if not client.login(**credentials):
        raise RuntimeError("The isolated account could not log in.")
    response = client.get(LIST)
    if response.status_code != 200:
        raise RuntimeError(f"{LIST} returned HTTP {response.status_code}")
    cards = response.json()["prompts"]
    client.logout()
    return before, after, cards, credentials


def export(run, before, after, cards):
    from agent.prompt_catalog_v2 import REVISIONS, revised

    def digest(text):
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    hidden = {i for i, row in before.items() if row["hidden"]}
    ids = [card["index"] for card in cards]
    assert hidden == {121, 122}, f"Unexpected hidden cards: {hidden}"
    assert before.keys() == after.keys() and all(before[i] == after[i] for i in hidden)
    assert set(ids) == before.keys() - hidden and len(ids) == len(set(ids))
    keys = {(before[i]["category"], before[i]["sort_rank"]) for i in ids}
    assert keys == REVISIONS.keys() and len(keys) == len(ids), "Revision coverage differs from visible rows"
    titles = set()
    originals = {}
    counts = {"visible": len(ids), "hidden": len(hidden), "changed": 0, "before_chars": 0, "after_chars": 0}
    for card in cards:
        i = card["index"]
        previous, current = before[i], after[i]
        old, new = previous["promptContent"], current["promptContent"]
        name, category, rank = current["promptName"], current["category"], current["sort_rank"]
        assert previous == {**current, "promptContent": old}, f"Metadata changed for #{i}"
        assert (name, category) == (card["name"], card["category"]), f"API metadata mismatch for #{i}"
        revision = REVISIONS[category, rank]
        assert card["title"] == revision.title, f"API title mismatch for #{i}"
        assert digest(old) == revision.before, f"Unexpected original #{i}"
        expected = revised(old, revision)
        assert digest(expected) == revision.after, f"Unexpected revision #{i}"
        assert new == expected == card["content"], f"Database or endpoint mismatch for #{i}"
        assert revised(new, revision, reverse=True) == old, f"Reverse text mismatch for #{i}"
        title = revision.title.strip().casefold()
        assert title and title not in titles, f"Missing or duplicate title #{i}"
        titles.add(title)
        prior = Counter(FIELDS.findall(old))
        fields = Counter(FIELDS.findall(new))
        assert not prior - fields, f"Lost field in #{i}"
        assert all(f.startswith("[[") and f[2:-2].strip() for f in fields - prior), f"Invalid field in #{i}"
        assert 0 < len(new) <= len(old), f"Empty or longer text #{i}"
        originals[i] = old
        counts["changed"] += int(old != new)
        counts["before_chars"] += len(old)
        counts["after_chars"] += len(new)
    assert counts["after_chars"] < counts["before_chars"]
    log(f"{len(ids)} visible | {len(hidden)} hidden | {counts['changed']} revised | "
        f"{counts['before_chars']} -> {counts['after_chars']} characters")
    return counts, originals


def write_comparison(run, language, cards, originals):
    """Write an offline report using only the two freshly migrated catalogs."""
    from html import escape

    def local(english, spanish):
        return spanish if language == "es" else english

    modes = json.loads((run / "original-modes.json").read_text(encoding="utf-8"))
    title = local("Prompt catalog", "Catálogo de prompts")
    heading = local("Original", "Original"), local("Revised", "Actual")
    metric = local("characters", "caracteres")
    old_total = sum(len(text) for text in originals.values())
    new_total = sum(len(card["content"]) for card in cards)
    summary = local("drafts verified in Chrome", "borradores verificados en Chrome")
    note = local("No prompts were sent. Select a title to compare the text.",
                 "No se enviaron mensajes. Selecciona un título para comparar los textos.")
    markup = [
        f'<!doctype html><html lang="{language}"><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">',
        f'<title>Tlamatini · {title}</title>',
        """<style>
        *{box-sizing:border-box}body{margin:0;background:#eff4f8;color:#173049;font:16px/1.5 system-ui}
        main{max-width:1220px;padding:26px 18px;margin:auto}
        header{background:#122d43;border-radius:18px;color:white;padding:24px 30px}
        h1,p{margin:6px 0}h1{font-size:clamp(26px,4vw,42px);letter-spacing:-.03em}
        header b{color:#89edda}details{margin:10px 0;border-radius:10px;background:white}
        summary{cursor:pointer;padding:16px;overflow-wrap:anywhere}small{color:#17635e;float:right}
        summary:hover,summary:focus-visible{background:#d8f5f0}section{display:grid;gap:12px;
        grid-template-columns:repeat(auto-fit,minmax(min(100%,370px),1fr));padding:0 16px 16px}
        article{padding:16px;background:#f3f6fa;border-radius:8px;min-width:0}
        article+article{background:#edfaf6}pre{white-space:pre-wrap;overflow-wrap:anywhere;
        font:15px/1.55 system-ui;margin-bottom:0}details p{font-size:14px;color:#516882;padding:0 16px}
        @media(max-width:700px){small{float:none;display:block}}
        </style><main><header>""",
        f"<b>TLAMATINI &nbsp; / &nbsp; {language.upper()}</b><h1>{title}</h1>",
        f"<p>{len(cards)} {summary} · {old_total:,} → {new_total:,} {metric} "
        f"<b>−{100 * (1 - new_total / old_total):.1f}%</b></p><p>{note}</p></header>",
    ]
    lines = ["id\tstatus\told_chars\tcurrent_chars\tdelta\tfields\tcategory\ttitle"]
    for card in cards:
        index = card["index"]
        old, new = originals[index], card["content"]
        delta = len(new) - len(old)
        title = escape(card["title"])
        mode = escape(" · ".join(modes[str(index)]))
        lines.append("\t".join(map(str, (index, "PASS", len(old), len(new), delta,
                                         len(FIELDS.findall(new)), card["category"], card["title"]))))
        markup.append(f"<details><summary><small>{len(old):,} → {len(new):,} {metric}</small>"
                      f"<b>#{index:02d}</b> &nbsp; {title}</summary><p>{mode}</p><section>")
        for label, text in zip(heading, (old, new)):
            markup.append(f"<article><b>{label}</b><pre>{escape(text)}</pre></article>")
        markup.append("</section></details>")
    markup.append("</main></html>")
    (run / "comparison.html").write_text("\n".join(markup), encoding="utf-8")
    (run / "results.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")


@contextmanager
def catalog_server():
    """Serve the real login, chat, catalog and static assets only, on loopback."""
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    from django.core.handlers.wsgi import WSGIHandler
    from django.core.servers.basehttp import ThreadedWSGIServer, WSGIRequestHandler

    class Handler(WSGIRequestHandler):
        def log_message(self, *args):
            # Keep progress readable while Chrome requests the page assets.
            pass

    app = StaticFilesHandler(WSGIHandler())
    with ThreadedWSGIServer(("127.0.0.1", 0), Handler) as server:
        host = f"127.0.0.1:{server.server_port}"

        def restricted(env, start):
            path, method = env["PATH_INFO"], env["REQUEST_METHOD"]
            read = method == "GET" and (path in ("/", CHAT, LIST) or path.startswith("/static/"))
            login = method == "POST" and path == "/"
            # No WebSocket, agent execution, model calls, uploads or admin views.
            if env.get("HTTP_HOST") != host or not (read or login):
                start("404 Not Found", [("Content-Length", "0")])
                return [b""]

            def local_response(status, headers, exc_info=None):
                headers.append(("Content-Security-Policy", "connect-src 'self'; form-action 'self'"))
                return start(status, headers, exc_info)

            return app(env, local_response)

        server.set_app(restricted)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield "http://" + host
        finally:
            server.shutdown()
            thread.join()


def browser_review(run, credentials, originals, cards):
    from check_python_quality import require_visible_console
    from playwright.sync_api import sync_playwright
    from prompt_flow_connections_visible import require_browser_foreground
    import panel_search_title_visible as visible
    from tests_e2e.test_prompts_catalog_visual import verify_catalog_insertions

    visible.OUT = run
    visible.RUNTIME = run
    require_visible_console()
    # Django's Windows selector loop cannot spawn the Playwright driver.
    # Only the standalone test process needs a subprocess-capable event loop.
    if sys.platform == "win32":
        import asyncio

        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    with catalog_server() as origin, sync_playwright() as playwright:
        log(f"Opening isolated chat on {origin} in visible Chrome")
        context = playwright.chromium.launch_persistent_context(
            str(run / "chrome"), channel="chrome", headless=False, chromium_sandbox=True,
            no_viewport=True, accept_downloads=False, service_workers="block",
            args=["--start-maximized", "--disable-background-networking", "--disable-sync"])
        try:
            page = context.pages[0] if context.pages else context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/?next=" + CHAT)
            page.bring_to_front()
            page.locator("#id_username").wait_for(state="visible")
            page.wait_for_function("() => !document.hidden && document.hasFocus()", timeout=300000)
            page.wait_for_timeout(800)  # Let Windows finish painting the maximized window for Shoter.
            visible.visibility_gate("browser", page)

            def foreground(message):
                require_browser_foreground(page)
                page.wait_for_function("() => !document.hidden && document.hasFocus()", timeout=300000)
                log(message)

            def snapshot(tag):
                foreground(f"Shoter | {tag}")
                visible.photograph(tag)
                page.screenshot(path=run / f"{tag}-page.png", animations="disabled")

            foreground("Signing in with the temporary non-administrator account")
            page.locator("#id_username").fill(credentials["username"])
            page.locator("#id_password").fill(credentials["password"])
            page.locator('form button[type="submit"]').click()
            credentials.clear()
            page.wait_for_url(origin + CHAT, timeout=90000)
            page.locator("#prompts-catalog").wait_for(state="visible")
            foreground("Checking original toolbar modes with the page's own classifier")
            # Evaluate the actual tools_dialog.js classifier on the BEFORE text.
            # Comparing new badges only with new checkboxes could hide mode drift.
            modes = page.evaluate("""rows => Object.fromEntries(
                rows.map(([id, text]) => [id, classifyPromptModes(text)]))""", list(originals.items()))
            save(run / "original-modes.json", modes)
            page.locator("#prompts-catalog").click()
            titles = page.locator("#tools-body .prompt-card-title")
            titles.first.wait_for(state="visible")
            assert titles.all_text_contents() == [c["title"] for c in cards], "Rendered titles differ from API"
            snapshot("catalog")
            count = verify_catalog_insertions(page, expected_modes=modes, progress=foreground, screenshot=snapshot)
            assert count == len(cards), "Incomplete browser walk"
            foreground(f"Verified {count} insertions, two searches and all four toolbar checkboxes")
            if errors:
                save(run / "browser-errors.json", errors)
                raise RuntimeError(f"{len(errors)} uncaught page errors. See browser-errors.json")
            snapshot("finished")
            return count
        finally:
            context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", action="store_true", help="Run the visible Chrome suite (default)")
    parser.parse_args()
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(SCRIPTS), str(SOURCE), str(ROOT)]
    from check_python_quality import require_visible_console

    require_visible_console()
    run = (ROOT / "Temp" / "prompt-catalog-visual" / str(time.time_ns())).resolve()
    profiles = Path(os.environ.get("SystemDrive", "C:") + "/Users")
    if not run.is_relative_to(ROOT) or run.is_relative_to(Path.home().resolve()) or run.is_relative_to(profiles):
        raise SystemExit("Use an application-owned location outside user profiles.")
    run.mkdir(parents=True, exist_ok=False)
    log(f"Evidence: {run}")
    language = configure(run)
    from django.db import connections

    report = {"edition": language, "mode": "chrome", "passed": False}
    try:
        before, after, cards, credentials = migrated_catalog(language)
        counts, originals = export(run, before, after, cards)
        report.update(counts)
        report["insertions"] = browser_review(run, credentials, originals, cards)
        from agent.models import AgentMessage

        assert not AgentMessage.objects.exists(), "Unexpected chat messages in the test database"
        write_comparison(run, language, cards, originals)
        report["passed"] = True
        log(f"PASS | {language.upper()} | {report['mode']} | {len(cards)} prompts | {run}")
    finally:
        connections.close_all()
        save(run / "summary.json", report)


if __name__ == "__main__":
    main()
